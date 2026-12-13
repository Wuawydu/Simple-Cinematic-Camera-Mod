-- Optional gamepad shortcuts for Simple Cinematic Camera Mod (Vise Luau script).
-- Not part of the release archive: copy this file next to the generated
-- scripts/vi_cinematic.luau in the runner's Vise "scripts" folder. Vise
-- hot-reloads it. To remove it, delete the file.
--
-- Hold the MODIFIER button, then TAP one of:
--   NEXT_BUTTON  -> next plan in the catalog (and hold it)
--   PREV_BUTTON  -> previous plan (and hold it)
--   LOCK_BUTTON  -> toggle manual hold of the current shot
--
-- Limits:
--  * Vise scripts can read pad buttons but cannot consume them, so every button
--    here also reaches the game. Choose buttons that do nothing useful for you
--    while in vehicle-cinematic mode (see the game's own controls).
--  * The default modifier is R3. In vehicle-cinematic mode the game itself
--    switches to its next camera when R3 is pressed, so the game may change the
--    camera when you release R3. Shoulder buttons (LB/RB) are not used by default
--    because they open game menus. The button is configurable below.
--  * Every request replaces the previous one that is still being prepared, so
--    wait for the plan to become active (about a second) before the next tap.
--    COOLDOWN_SECONDS enforces a minimum gap.
--  * The plan list below mirrors camera-plans.json (build-bound ids). Keep it in
--    sync if the catalog changes.

-- ===== CONFIGURATION =====
local MODIFIER_BUTTON = "R3"          -- hold (right stick click). Names: see vise.input pad button names.
local NEXT_BUTTON = "DPAD_RIGHT"
local PREV_BUTTON = "DPAD_LEFT"
local LOCK_BUTTON = "DPAD_DOWN"
local COOLDOWN_SECONDS = 1.0
local DEBUG_LOG = false               -- true: log every button seen (diagnosis)
local PLAN_IDS = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 18, 19, 21, 23, 24, 25, 26}
-- =========================

local elapsed = 0
local lastFire = -100
local position = 0

local function dbg(text)
    if DEBUG_LOG then
        vise.log("[VI-Cam-Pad] " .. text)
    end
end

local function ready()
    return (elapsed - lastFire) >= COOLDOWN_SECONDS
end

local function step(delta)
    if not ready() then
        dbg("ignored (cooldown)")
        return
    end
    lastFire = elapsed
    position = ((position - 1 + delta) % #PLAN_IDS) + 1
    local id = PLAN_IDS[position]
    vise.events.emit("vi_cinematic.select", id)
    vise.log("[VI-Cam-Pad] plan " .. position .. "/" .. #PLAN_IDS .. " (id " .. id .. ")")
end

local function lock()
    if not ready() then
        dbg("ignored (cooldown)")
        return
    end
    lastFire = elapsed
    vise.events.emit("vi_cinematic.toggle")
    vise.log("[VI-Cam-Pad] toggle hold")
end

vise.log("[VI-Cam-Pad] ready: hold " .. MODIFIER_BUTTON .. " and tap " .. NEXT_BUTTON .. " / " .. PREV_BUTTON .. " / " .. LOCK_BUTTON)

vise.on_tick(function(dt)
    if type(dt) == "number" and dt > 0 and dt < 1 then
        elapsed += dt
    end
    -- Read every edge each tick so none is missed.
    local nextTap = vise.input.pad_just_pressed(NEXT_BUTTON)
    local prevTap = vise.input.pad_just_pressed(PREV_BUTTON)
    local lockTap = vise.input.pad_just_pressed(LOCK_BUTTON)
    if vise.input.pad_is_down(MODIFIER_BUTTON) then
        if nextTap then
            dbg(MODIFIER_BUTTON .. " + " .. NEXT_BUTTON)
            step(1)
        elseif prevTap then
            dbg(MODIFIER_BUTTON .. " + " .. PREV_BUTTON)
            step(-1)
        elseif lockTap then
            dbg(MODIFIER_BUTTON .. " + " .. LOCK_BUTTON)
            lock()
        end
    end
end)
