-- VI-Cinematic: read-only discovery probe, NOT the manual-camera mod yet.
-- All game calls are on the script thread; render callbacks only queue commands.
local recording, elapsed, accumulator, sequence, markers = false, 0, 0, 0, 0
local pendingToggle, pendingMark, pendingRestore = false, false, false
local status = "Ready for an in-vehicle capture"
local cinematic, idle, vehicle, lastState = false, false, false, ""
local coord, rotation, fov = nil, nil, nil
local errors = {}

local function query(name, signature, ...)
    local result = table.pack(pcall(vise.native.call, name, signature, ...))
    if not result[1] then
        if not errors[name] then
            errors[name] = true
            vise.log("[VI-Cam] native_failed " .. name)
        end
        return nil
    end
    return table.unpack(result, 2, result.n)
end

local function sample()
    cinematic = query("CAMERA::IS_CINEMATIC_CAM_RENDERING", "->b")
    idle = query("CAMERA::IS_CINEMATIC_IDLE_CAM_RENDERING", "->b")
    local ped = query("PLAYER::PLAYER_PED_ID", "->h")
    vehicle = nil
    if vise.native.handle_valid(ped) then
        local veh = query("PED::GET_VEHICLE_PED_IS_USING", "h,b->h", ped, false)
        vehicle = vise.native.handle_valid(veh)
    end
    local x, y, z = query("CAMERA::GET_FINAL_RENDERED_CAM_COORD", "->v3")
    coord = if type(x) == "number" and type(y) == "number" and type(z) == "number" then {x,y,z} else nil
    local rx, ry, rz = query("CAMERA::GET_FINAL_RENDERED_CAM_ROT", "i32->v3", 2)
    rotation = if type(rx) == "number" and type(ry) == "number" and type(rz) == "number" then {rx,ry,rz} else nil
    fov = query("CAMERA::GET_FINAL_RENDERED_CAM_FOV", "->f32")
end

local function vector(v)
    return if v then string.format("%.4f,%.4f,%.4f", v[1],v[2],v[3]) else "unavailable"
end

local function stop(reason)
    if recording then
        vise.log(string.format("[VI-Cam] stop t=%.3f samples=%d markers=%d reason=%s",elapsed,sequence,markers,reason))
    end
    recording = false
    status = "Capture stopped: " .. reason
end

vise.events.on("vise.mods.restore_all", function() pendingRestore = true end)
vise.on_unload(function(reason) stop(reason) end)
vise.on_tick(function(dt)
    local recordKey = vise.input.just_pressed("END")
    local markerKey = vise.input.just_pressed("NUMPAD0")
    local chord = vise.input.is_down("CTRL") and vise.input.is_down("ALT")
    if pendingRestore then
        pendingRestore, pendingToggle, pendingMark = false, false, false
        stop("restore_all")
        return
    end
    if not vise.native.available() then
        pendingToggle, pendingMark = false, false
        stop("natives unavailable")
        return
    end
    if pendingToggle or (chord and recordKey) then
        pendingToggle = false
        if recording then stop("command") else
            recording, elapsed, accumulator, sequence, markers = true, 0, 0, 0, 0
            errors, lastState = {}, ""
            status = "Recording - Ctrl+Alt+NumPad0 at each visible cut"
            vise.log("[VI-Cam] start schema=1 build=1.0.2.1 rotation=raw no_camera_writes=true")
        end
    end
    if not recording then pendingMark = false; return end
    if type(dt) ~= "number" or dt ~= dt or dt < 0 or dt > 1 then dt = 0 end
    elapsed += dt
    accumulator += dt
    if accumulator >= 0.1 then
        accumulator = 0
        sequence += 1
        sample()
        local state = string.format("cine=%s idle=%s vehicle=%s",tostring(cinematic),tostring(idle),tostring(vehicle))
        if state ~= lastState then
            vise.log(string.format("[VI-Cam] state t=%.3f %s",elapsed,state))
            lastState = state
        end
        vise.log(string.format("[VI-Cam] sample n=%d t=%.3f xyz=%s rot_raw=%s fov=%s",sequence,elapsed,vector(coord),vector(rotation),tostring(fov)))
    end
    if pendingMark or (chord and markerKey) then
        pendingMark = false
        markers += 1
        vise.log(string.format("[VI-Cam] marker n=%d t=%.3f sample=%d",markers,elapsed,sequence))
    end
    if elapsed >= 300 then stop("five-minute limit") end
end)

vise.ui.on_hud(function()
    if not recording then return end
    vise.ui.draw_rect(24,190,420,58,0.04,0.08,0.12,0.85,6)
    vise.ui.draw_text(36,200,string.format("VI-CAM REC %.1fs | markers %d",elapsed,markers),0.4,0.9,1,1)
    vise.ui.draw_text(36,222,"Ctrl+Alt+NumPad0: cut marker | Ctrl+Alt+End: stop",1,1,1,1)
end)
vise.log("[VI-Cam] ready read-only Ctrl+Alt+End=record Ctrl+Alt+NumPad0=marker")
