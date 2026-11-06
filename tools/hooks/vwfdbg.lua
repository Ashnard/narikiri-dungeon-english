-- vwfdbg.lua: remote control for mGBA, so Python can single-step a Game Boy core.
--
-- Why this exists: finding the routine that turns the text buffer at 0xC74A into VRAM tile writes needed a real
-- debugger. PyBoy only gives one PC sample per frame with no watchpoints; mGBA's GDB stub is GBA-only. mGBA 0.10 does
-- expose `emu:step()` (one instruction), `emu:readRegister()`, memory domains and TCP sockets, which together are
-- enough to implement a watchpoint in software: single-step, compare memory before and after, and record the PC that
-- changed it.
--
-- The script is the TCP *client*, not the server. mGBA's `socket:accept()` blocks the emulator thread, and the whole
-- point is to keep control flowing one frame at a time, so Python listens first and the script connects out. Commands
-- arrive on the 'received' callback, which mGBA polls once per frame.
--
-- Protocol: newline-terminated ASCII, one reply line per command.
--   ping                    -> PONG
--   pc                      -> PC=XXXX
--   reg NAME                -> REG NAME=XX            (a,b,c,d,e,f,h,l,bc,de,hl,af,pc,sp)
--   read ADDR LEN           -> DATA <hex>             (bus address space)
--   readd DOMAIN ADDR LEN   -> DATA <hex>             (domain: vram, wram, hram, io, oam, cart0)
--   step N                  -> OK STEPS=<n> PC=XXXX
--   frame N                 -> OK FRAMES=<n> PC=XXXX
--   key KEY                 -> OK                     (press+release for one frame)
--   watch STEPMAX          -> the reason this script exists; see below
--   shot PATH               -> OK SHOT=<path>
--   quit                    -> BYE

local PORT = tonumber(os.getenv and os.getenv("VWF_PORT") or nil) or 45454
local HOST = "127.0.0.1"

local sock = socket.connect(HOST, PORT)
if not sock then
    console:error("vwfdbg: could not connect to " .. HOST .. ":" .. PORT .. " - start the Python listener first")
    return
end
console:log("vwfdbg: connected to " .. HOST .. ":" .. PORT)

local function hexbyte(v)
    return string.format("%02X", v & 0xFF)
end

local function hexrange(addr, len, domain)
    local out = {}
    for i = 0, len - 1 do
        local v
        if domain then
            v = emu.memory[domain]:read8(addr + i)
        else
            v = emu:read8((addr + i) & 0xFFFF)
        end
        out[#out + 1] = hexbyte(v)
    end
    return table.concat(out)
end

local function pc()
    -- readRegister returns the value as a string in mGBA's Lua bindings, and the width is platform-dependent, so hand
    -- it to Python unformatted and let the client parse. Formatting it here produced 28-bit nonsense for a 16-bit PC.
    return tostring(emu:readRegister("pc"))
end

-- Implement a watchpoint by stepping: run up to STEPMAX instructions, and after each one compare a window of memory.
-- Report every change with the PC that caused it. This is slow by design (Lua, one instruction at a time) but it is
-- exactly the capability the rest of the project lacked.
local function watch(addr, len, stepmax, domain)
    local before = {}
    for i = 0, len - 1 do
        before[i] = domain and emu.memory[domain]:read8(addr + i) or emu:read8((addr + i) & 0xFFFF)
    end
    local events = {}
    for n = 1, stepmax do
        local here = pc()
        emu:step()
        for i = 0, len - 1 do
            local now = domain and emu.memory[domain]:read8(addr + i) or emu:read8((addr + i) & 0xFFFF)
            if now ~= before[i] then
                events[#events + 1] = string.format("%s:%04X:%02X>%02X", here, addr + i, before[i], now)
                before[i] = now
            end
        end
        if #events > 24 then
            break
        end
    end
    return table.concat(events, ",")
end

local function handle(line)
    local verb, rest = line:match("^(%S+)%s*(.*)$")
    if not verb then return "ERR empty" end

    if verb == "ping" then
        return "PONG"

    elseif verb == "pc" then
        return "PC=" .. pc()

    elseif verb == "reg" then
        local ok, v = pcall(function() return emu:readRegister(rest) end)
        if not ok then return "ERR reg " .. tostring(v) end
        return "REG " .. rest .. "=" .. tostring(v)

    elseif verb == "read" then
        local a, n = rest:match("(%x+)%s+(%d+)")
        if not a then return "ERR usage: read ADDR LEN" end
        return "DATA " .. hexrange(tonumber(a, 16), tonumber(n), nil)

    elseif verb == "readd" then
        local dom, a, n = rest:match("(%S+)%s+(%x+)%s+(%d+)")
        if not dom then return "ERR usage: readd DOMAIN ADDR LEN" end
        if not emu.memory[dom] then return "ERR no domain " .. dom end
        return "DATA " .. hexrange(tonumber(a, 16), tonumber(n), dom)

    elseif verb == "step" then
        local n = tonumber(rest) or 1
        for _ = 1, n do emu:step() end
        return string.format("OK STEPS=%d PC=%s", n, pc())

    elseif verb == "frame" then
        local n = tonumber(rest) or 1
        for _ = 1, n do emu:runFrame() end
        return string.format("OK FRAMES=%d PC=%s", n, pc())

    elseif verb == "key" then
        local k = C.GB_KEY[rest]
        if not k then return "ERR no key " .. rest end
        emu:setKeys(1 << k)
        emu:runFrame()
        emu:clearKeys(1 << k)
        return "OK"

    elseif verb == "watch" then
        local a, n, m, dom = rest:match("(%x+)%s+(%d+)%s+(%d+)%s*(%S*)")
        if not a then return "ERR usage: watch ADDR LEN STEPMAX [domain]" end
        if dom == "" then dom = nil end
        return "WATCH " .. watch(tonumber(a, 16), tonumber(n), tonumber(m), dom)

    elseif verb == "shot" then
        emu:screenshot(rest)
        return "OK SHOT=" .. rest

    elseif verb == "quit" then
        return "BYE"
    end
    return "ERR unknown " .. tostring(verb)
end

local pending = ""

sock:add("received", function()
    local data = sock:receive(4096)
    if not data then return end
    pending = pending .. data
    while true do
        local line, rest = pending:match("^([^\r\n]*)\r?\n(.*)$")
        if not line then break end
        pending = rest
        if line ~= "" then
            local reply = handle(line)
            sock:send(reply .. "\n")
            if line == "quit" then
                console:log("vwfdbg: bye")
                return
            end
        end
    end
end)

sock:add("error", function()
    console:error("vwfdbg: socket error")
end)

console:log("vwfdbg: ready")
