function ISA_ExpandedRecipesEnabled()
    local sandbox = SandboxVars and SandboxVars.ISA
    return sandbox ~= nil and sandbox.enableExpandedRecipes == true
end
