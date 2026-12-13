local tick
local held,pressed={},{}
local emitted={}
vise={
 log=function() end,
 on_tick=function(fn) tick=fn end,
 input={
  pad_just_pressed=function(name) local value=pressed[name];pressed[name]=nil;return value==true end,
  pad_is_down=function(name) return held[name]==true end,
 },
 events={emit=function(name,value) table.insert(emitted,{name=name,value=value}) end},
}
local function advance(dt) tick(dt) end
local function waitCooldown() advance(0.6);advance(0.6);advance(0.6) end
