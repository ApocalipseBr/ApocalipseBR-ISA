require "ActionManager"
require "Items/AcceptItemFunction"

local carBatteries = {
    ["Base.CarBattery1"] = { ah = 50, degrade = 10 },
    ["Base.CarBattery2"] = { ah = 100, degrade = 6 },
    ["Base.CarBattery3"] = { ah = 75, degrade = 8 },
}

local function roundToNumber(value, step)
    return math.ceil(value / step - 0.5) * step
end

local function getCarBattery(recipeData)
    local inputs = recipeData:getAllConsumedItems()
    for i = 0, inputs:size() - 1 do
        local item = inputs:get(i)
        local battery = carBatteries[item:getFullType()]
        if battery then
            return item, battery
        end
        if ItemTag and item:hasTag(ItemTag.CAR_BATTERY) then
            return item, carBatteries["Base.CarBattery1"]
        end
    end
end

local function getWiringWear(player)
    return math.min(10, ZombRand(1 + player:getPerkLevel(Perks.Electricity)))
end

local function syncCraftedBattery(item)
    if not isServer() then return end
    -- Handcraft publishes the output before invoking OnCreate.
    local worldItem = item:getWorldItem()
    if worldItem then
        worldItem:sendObjectChange(IsoObjectChange.SWAP_ITEM)
    else
        item:syncItemFields()
    end
end

AcceptItemFunction.ISA_Batteries = function(container, item)
    return item:getModData().ISA_maxCapacity ~= nil
end

function OnCreate_ISA_wireCarBattery(recipeData, player)
    local carBattery, batteryInfo = getCarBattery(recipeData)
    local result = recipeData:getFirstCreatedItem()
    if not carBattery or not result or not player then return end

    local skillMod = getWiringWear(player)
    local qualityMod = math.min(11, ZombRand(9, 11) + skillMod / 4) / 10

    local resultData = result:getModData()
    resultData.unwiredType = carBattery:getFullType()
    if carBattery:hasModData() then
        resultData.unwiredData = carBattery:getModData()
    end
    resultData.ISA_maxCapacity = roundToNumber(batteryInfo.ah * qualityMod, 5)
    resultData.ISA_BatteryDegrade = batteryInfo.degrade / qualityMod

    result:setCurrentUsesFloat(carBattery:getCurrentUsesFloat())
    result:setCondition(carBattery:getCondition() - ZombRand(1, 12 - skillMod))
    syncCraftedBattery(result)
end

function OnCreate_ISA_unwireCarBattery(recipeData, player)
    if not player then return end
    local inputs = recipeData:getAllConsumedItems()
    for i = 0, inputs:size() - 1 do
        local wiredBattery = inputs:get(i)
        if wiredBattery:getFullType() == "ISA.WiredCarBattery" then
            local oldData = wiredBattery:getModData()
            local fullType = oldData.unwiredType
            local scriptItem = type(fullType) == "string" and getScriptManager():getItem(fullType)
            if not scriptItem or not (carBatteries[fullType] or (ItemTag and scriptItem:hasTag(ItemTag.CAR_BATTERY))) then
                fullType = "Base.CarBattery1"
            end
            local item = InventoryItemFactory.CreateItem(fullType)
            if oldData.unwiredData then
                local newData = item:getModData()
                for key, value in pairs(oldData.unwiredData) do
                    newData[key] = value
                end
            end
            local skillMod = getWiringWear(player)
            item:setCurrentUsesFloat(wiredBattery:getCurrentUsesFloat())
            item:setCondition(wiredBattery:getCondition() - ZombRand(1, 12 - skillMod))
            Actions.addOrDropItem(player, item)
            return
        end
    end
end

function OnCreate_ISA_createDiyBattery(recipeData)
    local carBattery, batteryInfo = getCarBattery(recipeData)
    local result = recipeData:getFirstCreatedItem()
    if not carBattery or not result then return end

    local capacity = batteryInfo.ah * SandboxVars.ISA.DIYBatteryMultiplier / 100
    result:getModData().ISA_maxCapacity = math.max(1, roundToNumber(capacity, 5))
    result:setCurrentUsesFloat(0)
    result:setCondition(carBattery:getCondition())
    syncCraftedBattery(result)
end
