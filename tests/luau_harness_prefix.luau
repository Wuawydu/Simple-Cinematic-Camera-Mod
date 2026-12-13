local tick, menu, hud, unload
local logs, keys, buttons = {}, {}, {}
local available, failNative, inTick = true, nil, false
local function check(value, message) assert(value, message) end
local function contains(text)
    for _,line in logs do if string.find(line,text,1,true) then return true end end
    return false
end
vise = {
    log = function(line) check(#line <= 256,"log exceeds VISE sink limit"); table.insert(logs,line) end,
    on_tick = function(fn) tick = fn end,
    on_unload = function(fn) unload = fn end,
    native = {
        available = function() return available end,
        handle_valid = function(h) return type(h) == "string" and #h == 16 end,
        call = function(name, sig, ...)
            check(inTick,"native call outside script tick")
            check(not string.find(name,"SET_",1,true),"camera write")
            if name == failNative then error("native unavailable") end
            if name == "PLAYER::PLAYER_PED_ID" or name == "PED::GET_VEHICLE_PED_IS_USING" then return string.rep("h",16) end
            if sig == "->b" then return false end
            if sig == "->f32" then return 55 end
            if string.find(sig,"v3",1,true) then return 1,2,3 end
            error("unexpected native "..name)
        end,
    },
    input = {
        just_pressed = function(key) local value=keys[key];keys[key]=false;return value end,
        is_down = function(key) return keys[key] == true end,
    },
    events = {on=function() end},
    ui = {
        on_menu=function(fn) menu=fn end,
        on_hud=function(fn) hud=fn end,
        window=function(_,fn) fn() end,
        text=function() end, separator=function() end,
        button=function(label) local value=buttons[label];buttons[label]=false;return value end,
        draw_rect=function() end, draw_text=function() end,
    },
}
local function advance(dt)
    inTick=true;tick(dt);inTick=false
end
