-- Optional gamepad shortcuts for Simple Cinematic Camera Mod (Vise Luau script).
-- Optional addon: copy this file next to the generated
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
--  * The default modifier is LB. R3 is deliberately avoided because it switches
--    cinematic cameras in the game. LB is not consumed either; change the
--    modifier below if it conflicts with your preferred game controls.
--  * Every request replaces the previous one that is still being prepared, so
--    wait for the plan to become active (about a second) before the next tap.
--    COOLDOWN_SECONDS enforces a minimum gap.
--  * Requires the updated main UI with vi_cinematic.step support. Steps are
--    relative to the engine's active plan, including changes made by keyboard.

-- ===== CONFIGURATION =====
local MODIFIER_BUTTON = "LB"          -- hold (left shoulder). Names: see vise.input pad button names.
local NEXT_BUTTON = "DPAD_RIGHT"
local PREV_BUTTON = "DPAD_LEFT"
local LOCK_BUTTON = "DPAD_DOWN"
local COOLDOWN_SECONDS = 1.5
local DEBUG_LOG = false               -- true: log every button seen (diagnosis)
-- =========================

local elapsed = 0
local lastFire = -100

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
    vise.events.emit("vi_cinematic.step", delta)
    vise.log("[VI-Cam-Pad] " .. (if delta > 0 then "next plan" else "previous plan"))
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
