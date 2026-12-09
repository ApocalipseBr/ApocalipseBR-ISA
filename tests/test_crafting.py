"""Regression checks for ISA magazine IDs and B42 craft callbacks."""
from pathlib import Path
import re
import unittest

from lupa.lua51 import LuaRuntime


MEDIA = Path(__file__).resolve().parents[1] / "ApocalipseBR-ISA/42/media"
LEGACY_RECIPES = {
    "MakeDIYBattery": "Make DIY Battery",
    "MakeSolarPanel": "Make Solar Panel",
    "MakeInverter": "Make Inverter",
}


class CraftingTest(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime()
        self.lua.execute("""
            SandboxVars = { ISA = { DIYBatteryMultiplier = 100 } }
            AcceptItemFunction = {}
            isServer = function() return true end
            IsoObjectChange = { SWAP_ITEM = "swap" }
            Perks = { Electricity = "electrical" }
            ItemTag = { CAR_BATTERY = "carbattery" }
            ZombRand = function(first, last) return last and first or 0 end

            function newItem(fullType, condition, charge, modData)
                local item = { fullType = fullType, condition = condition, charge = charge, modData = modData or {} }
                function item:getFullType() return self.fullType end
                function item:hasTag(tag)
                    return tag == ItemTag.CAR_BATTERY and self.fullType:match("CarBattery[123]$") ~= nil
                end
                function item:getModData() return self.modData end
                function item:hasModData() return next(self.modData) ~= nil end
                function item:getCondition() return self.condition end
                function item:setCondition(value) self.condition = value end
                function item:getCurrentUsesFloat() return self.charge end
                function item:setCurrentUsesFloat(value) self.charge = value end
                function item:getWorldItem() return self.worldItem end
                function item:syncItemFields() self.synced = true end
                return item
            end

            function recipeData(inputs, output)
                return {
                    getFirstCreatedItem = function() return output end,
                    getAllConsumedItems = function()
                        return {
                            size = function() return #inputs end,
                            get = function(_, i) return inputs[i + 1] end,
                        }
                    end,
                }
            end

            player = { getPerkLevel = function() return 5 end }
            Actions = { addOrDropItem = function(_, item) delivered = item end }
            InventoryItemFactory = { CreateItem = newItem }
            function getScriptManager()
                return { getItem = function(_, name) return newItem(name) end }
            end
            package.loaded["ActionManager"] = Actions
            package.loaded["Items/AcceptItemFunction"] = AcceptItemFunction
        """)
        for path in (
            "server/ImmersiveSolarArrays/Items/ISA_recipecode.lua",
            "shared/ImmersiveSolarArrays/Items/ISA_RecipeRules.lua",
        ):
            self.lua.execute((MEDIA / "lua" / path).read_text())

    def test_manual_uses_current_ids_and_recipes_accept_the_old_ids(self):
        items = (MEDIA / "scripts/generated/items/items_immersivesolar.txt").read_text()
        recipes = (MEDIA / "scripts/generated/recipes/recipes_immersivesolar.txt").read_text()
        taught = re.search(r"LearnedRecipes\s*=\s*([^,]+),", items)[1].split(";")
        for name, old in LEGACY_RECIPES.items():
            with self.subTest(recipe=name):
                self.assertIn(name, taught)
                self.assertNotIn(old, taught)
                self.assertRegex(recipes, rf"craftRecipe {name} \{{\s*MetaRecipe = {old},")
                if name != "MakeDIYBattery":
                    body = recipes.split(f"craftRecipe {name} {{", 1)[1].split("inputs {", 1)[0]
                    self.assertIn("OnAddToMenu = ISA_ExpandedRecipesEnabled,", body)
                    self.assertIn("OnTest = ISA_ExpandedRecipesEnabled,", body)

    def test_expanded_recipes_follow_the_current_sandbox_value(self):
        globals_ = self.lua.globals()
        enabled = globals_.ISA_ExpandedRecipesEnabled
        self.assertFalse(enabled())
        globals_.SandboxVars.ISA.enableExpandedRecipes = True
        self.assertTrue(enabled())
        globals_.SandboxVars.ISA.enableExpandedRecipes = False
        self.assertFalse(enabled())

    def test_diy_battery_uses_vanilla_battery_and_syncs_inventory_or_floor_output(self):
        self.lua.execute("""
            local input = newItem("Base.CarBattery2", 73, 0.8)
            local scrap = newItem("Base.ElectronicsScrap", 100, 1)
            inventoryResult = newItem("ISA.DIYBattery", 100, 1)
            SandboxVars.ISA.DIYBatteryMultiplier = 125
            OnCreate_ISA_createDiyBattery(recipeData({scrap, input}, inventoryResult), player)

            floorResult = newItem("ISA.DIYBattery", 100, 1)
            floorResult.worldItem = { sendObjectChange = function(_, change) floorChange = change end }
            SandboxVars.ISA.DIYBatteryMultiplier = 1
            OnCreate_ISA_createDiyBattery(recipeData({input, scrap}, floorResult), player)
        """)
        result = self.lua.globals().inventoryResult
        self.assertEqual(result.modData.ISA_maxCapacity, 125)
        self.assertEqual(result.condition, 73)
        self.assertEqual(result.charge, 0)
        self.assertTrue(result.synced)
        self.assertEqual(self.lua.globals().floorResult.modData.ISA_maxCapacity, 1)
        self.assertEqual(self.lua.globals().floorChange, "swap")

    def test_wiring_and_unwiring_preserve_battery_type_charge_and_mod_data(self):
        self.lua.execute("""
            local original = newItem("Base.CarBattery3", 75, 0.6, { history = "vehicle" })
            wired = newItem("ISA.WiredCarBattery", 100, 1)
            OnCreate_ISA_wireCarBattery(recipeData({original}, wired), player)
            OnCreate_ISA_unwireCarBattery(recipeData({wired}), player)
        """)
        globals_ = self.lua.globals()
        self.assertEqual(globals_.wired.modData.ISA_maxCapacity, 65)
        self.assertTrue(globals_.wired.synced)
        self.assertEqual(globals_.delivered.fullType, "Base.CarBattery3")
        self.assertEqual(globals_.delivered.condition, 73)
        self.assertAlmostEqual(globals_.delivered.charge, 0.6)
        self.assertEqual(globals_.delivered.modData.history, "vehicle")
