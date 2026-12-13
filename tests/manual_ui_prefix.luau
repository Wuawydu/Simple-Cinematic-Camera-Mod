local TITLE_BASE="0x140000000"
local SESSION="test"
local callbacks={}
local storage={}
local mem={}
local function put32(a,v)
 local b=buffer.create(4);buffer.writeu32(b,0,v)
 for i=0,3 do mem[a+i]=buffer.readu8(b,i) end
end
local function ptr(a,v) put32(a,v%4294967296);put32(a+4,math.floor(v/4294967296)) end
local base=0x140000000
local manager,request,controller,node,cam=0x200000000,0x300000000,0x400000000,0x500000000,0x600000000
ptr(base+0x98C1478,manager);mem[manager+0x3F6]=1
ptr(manager+0x298,request);ptr(request+0x18,controller);ptr(controller,base+0x65B03D0)
ptr(controller+0xE8,node);ptr(node,base+0x65B08E0);ptr(node+0x18,cam);mem[node+0x30]=1
ptr(manager+0x230,cam);ptr(cam,base+0x65AF050);ptr(cam+0x10,0x124EE1360)
local keys={}
local clicks={}
vise={
 storage={get=function(k) return storage[k] end,set=function(k,v) storage[k]=v;return true end},
 memory={read=function(a,size)
  local b=buffer.create(size)
  for i=0,size-1 do if mem[a+i]==nil then return nil end;buffer.writeu8(b,i,mem[a+i]) end
  return b
 end},
 input={just_pressed=function(k) local v=keys[k];keys[k]=nil;return v end,is_down=function(k) return keys[k]==true end},
 on_tick=function(fn) callbacks.tick=fn end,on_unload=function(fn) callbacks.unload=fn end,
 events={on=function(name,fn) callbacks.events=callbacks.events or {};callbacks.events[name]=fn end},log=function() end,
 ui={on_menu=function(fn) callbacks.menu=fn end,on_hud=function(fn) callbacks.hud=fn end,
 window=function(_,fn) fn() end,text=function() end,separator=function() end,
 button=function(label) local v=clicks[label];clicks[label]=false;return v end,
 draw_rect=function() end,draw_text=function() end}
}


local renderedTexts,renderedRects,renderedPositions={},{},{}
local function hasText(value)
 for _,text in renderedTexts do if text==value then return true end end
 return false
end
local function clearDraws() renderedTexts={};renderedRects={};renderedPositions={} end
local function textY(value)
 for _,item in renderedPositions do if item.text==value then return item.y end end
 return nil
end
local function require(_) error("must not create a native/world-space list") end
vise.native={available=function() return true end}
vise.ui.on_menu=function() error("must not register a shared Vise/Insert menu") end
vise.ui.window=function() error("independent panel must not rely on trainer ImGui input") end
vise.ui.viewport_size=function() return 1280,720 end
vise.ui.draw_line=function() end
vise.ui.draw_rect=function(x,y,w,h,...) table.insert(renderedRects,{x,y,w,h}) end
vise.ui.draw_text=function(x,y,text,...) table.insert(renderedTexts,text);table.insert(renderedPositions,{text=text,y=y}) end

local UI_STATE="0x700000000"
local BRIDGE_TOKEN=1234
local bridge=0x700000000
for i=0,8191 do mem[bridge+i]=0 end
put32(bridge,2);put32(bridge+4,0x56494332);put32(bridge+8,2)
put32(bridge+12,3);put32(bridge+16,3);ptr(bridge+32,controller)
put32(bridge+40,1);put32(bridge+232,BRIDGE_TOKEN)
for i=0,2 do
 local row=bridge+240+i*80
 put32(row,i);put32(row+4,if i==0 then 11 elseif i==1 then 9 else 17)
 local label="Camera 0"..tostring(i+1)
 for j=1,#label do mem[row+8+j-1]=string.byte(label,j) end
end
