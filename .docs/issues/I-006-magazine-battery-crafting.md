# I-006 ISA magazine and battery crafting

Status **Corrected in source. Dedicated-server retest pending.**

## Symptoms and cause

Players reported that the DIY deep-cycle battery, inverter, and solar panel could remain locked after reading the ISA magazine. The [magazine definition](../../ApocalipseBR-ISA/42/media/scripts/generated/items/items_immersivesolar.txt) still taught the spaced names that commit `9531137` replaced with stable recipe IDs. B42 checks the character's saved recipe knowledge against the ID, meta-recipe, or localized name. Electrical 5 also applies to these recipes, subject to vanilla's recipe-at-hand rules.

The battery recipes used the B41 callback signature. B42 supplies the recipe data and character. The DIY recipe consumes a vanilla car battery whose capacity must come from the model's ISA capacity table. The factory 200 Ah deep-cycle battery is a separate loot item.

The Expanded Recipes setting targeted B41 recipe names and APIs. The panel and inverter use B42 handcrafting.

## Correction

- The magazine teaches the current IDs. Each renamed recipe declares its old name as `MetaRecipe`, so existing characters retain recipe knowledge.
- The battery callbacks read consumed and created items through `CraftRecipeData`. The DIY output inherits the source condition, starts empty, and uses the source model's nominal capacity scaled by the sandbox multiplier. Tagged batteries from other mods use the standard car battery capacity when no model entry exists.
- Wiring preserves source type, charge, and custom data. Unwiring delivers the recovered item through the vanilla inventory-or-drop helper. Inventory and ground outputs use the corresponding vanilla synchronization paths after B42 publishes the crafted battery.
- The Expanded Recipes setting controls both crafting-menu visibility and ingredient validation for the panel and inverter. Its existing default is off. A server that wants either craft must enable `ISA.enableExpandedRecipes`. The DIY and wiring recipes are available independently of that setting.

## Validation

The Lua regression checks exercise the recipe IDs and aliases, the sandbox callback, the craft result's charge, capacity and condition, both synchronization paths, and a wire/unwire round trip. On a dedicated server, verify an existing character with the old entries and a fresh character reading the manual. With Electrical 5 and complete materials, verify panel and inverter crafting with Expanded Recipes enabled, and their absence when disabled. Craft a DIY battery with space in inventory and with a full inventory, confirm the client's displayed values, then insert the battery into a power bank.
