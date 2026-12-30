--!nonstrict
-- TREKFLAX GTA6 (script del juego) 1.1.0
-- Lee lo que pasa en la partida y lo deja en scripts/.data/trekflax_gta6.json para el programa de Discord.
-- SOLO LEE: no cambia nada del juego ni de la partida, no pone menus ni dibuja en pantalla.
-- La deteccion de actividades viene de GTA VI Rich Presence 2.0.3 (michaelpopi1, GPL-3.0). Licencia: GPL-3.0.

local Datos = require("trekflax_gta6_datos")

local VERSION = "1.1.0"
local CADA_S = 2.0 -- toma completa
local RAPIDO_S = 0.5 -- velocidad y distancia
local LATIDO_S = 10.0 -- escribe aunque nada cambie

-- ViceHook conoce estas funciones por numero, no por nombre
local NID = {
    ["CAMERA::IS_GAMEPLAY_CAM_RENDERING"] = "0xB7CB1BED799F158E",
    ["TASK::_GET_SCENARIO_OVERRIDE_HASH"] = "0xAFE15833077E8610",
    ["TASK::_GET_SCENARIO_TYPE_OF_POINT"] = "0x5197855056DBAF4A",
    ["ANIMSCENE::_IS_CUTSCENE_PLAYING"] = "0x5729033625EDA6F2",
    ["AUDIO::GET_CURRENT_TRACK_SOUND_NAME"] = "0x82C12348BE8EF532",
    ["AUDIO::_GET_CURRENT_TRACK_DURATION"] = "0xBD161DCEA2827A85",
    ["AUDIO::_GET_CURRENT_TRACK_TIME"] = "0x9F04FC8DDB7DC4CA",
    ["AUDIO::_GET_ENTITY_RADIO_IS_ON"] = "0x2D6C7D8A73506B74",
    ["AUDIO::_GET_ENTITY_RADIO_STATION"] = "0x383462BD52AD0E50",
    ["AUDIO::_GET_LOCAL_PLAYER_RADIO_IS_ON"] = "0x5B3F2FC4B516FABC",
    ["AUDIO::_GET_PLAYER_RADIO_STATION_HASH"] = "0x0329D4DB2FC4C2D5",
    ["DLC::GET_IS_INITIAL_LOADING_SCREEN_ACTIVE"] = "0x24BA3073F323F757",
    ["ENTITY::_GET_ENTITY_ATTACHED_TO_PED_LEFT_HAND"] = "0xECDA45FE2912BC38",
    ["ENTITY::_GET_ENTITY_ATTACHED_TO_PED_RIGHT_HAND"] = "0x562E4C2A72A20A2F",
    ["MISC::_GET_PAUSE_STATE_FLAGS"] = "0x720E1FEEB8C2F549",
    ["PED::IS_PED_IN_ANY_BOAT"] = "0xF73BB8B4588F1292",
    ["PLAYER::_GET_PARTNER_PED"] = "0xDA47D31E9BE29968",
    ["PLAYER::_GET_PLAYER_CHARACTER_HASH"] = "0x6BB683FC651CCE47",
    ["SCRIPT::HAS_SCRIPT_WITH_NAME_HASH_LOADED"] = "0xBB37C9E0E033A2A5",
    ["STREAMING::GET_PLAYER_SWITCH_TYPE"] = "0x749C90C786F9A031",
    ["VEHICLE::GET_DISPLAY_NAME_FROM_VEHICLE_MODEL"] = "0x18E48FD30685E9FA",
    ["VEHICLE::GET_VEHICLE_CLASS"] = "0xB9A1D69F41F0839E",
    ["VEHICLE::_GET_VEHICLE_MAKE_NAME_HASH_FROM_MODEL"] = "0xC25D404CF77FA2CD",
    ["WEAPON::GET_SELECTED_PED_WEAPON"] = "0xA8FED2547BDA3A0F",
}

local JASON, LUCIA = 0x072B3FF4, 0xD058819F
local RADIO_APAGADA = 0x077E9145
local SIN_ARMA = 0xA2719263

-- Llama a una funcion del juego sin que un fallo pare el script
local function N(nombre: string, firma: string, ...): (any, any, any)
    local ok, a, b, c = pcall(vise.native.call, NID[nombre] or nombre, firma, ...)
    if ok then
        return a, b, c
    end
    return nil, nil, nil
end
local function num(v: any): number
    return if type(v) == "number" and v == v then v else 0
end
local function vale(e: any): boolean
    return e ~= nil and vise.native.handle_valid(e) == true
end
local function existe(e: any): boolean
    return vale(e) and N("ENTITY::DOES_ENTITY_EXIST", "h->b", e) == true
end
local function mi_personaje(): any
    local p = N("PLAYER::PLAYER_PED_ID", "->h")
    return if vale(p) then p else nil
end
local function su_vehiculo(p: any): any
    local v = N("PED::GET_VEHICLE_PED_IS_USING", "h,b->h", p, false)
    return if existe(v) then v else nil
end
local function posicion(e: any): (number?, number, number)
    local x, y, z = N("ENTITY::GET_ENTITY_COORDS", "h,b->v3", e, true)
    if type(x) ~= "number" then
        return nil, 0, 0
    end
    return x, num(y), num(z)
end
local function red(v: number, n: number): number
    local k = 10 ^ n
    return math.floor(v * k + 0.5) / k
end

-- Textos del juego (nombre y marca del vehiculo)
local function etiqueta(hash: any): string
    if type(hash) ~= "number" or hash == 0 then
        return ""
    end
    local t = N("VISE::_GET_TEXT_LABEL", "u32->str", hash)
    if type(t) ~= "string" then
        return ""
    end
    local cero = string.find(t, "\0", 1, true)
    if cero ~= nil then
        t = string.sub(t, 1, cero - 1)
    end
    t = string.gsub(t, "~[^~]+~", "")
    t = string.gsub(string.gsub(t, "%s+", " "), "^%s*(.-)%s*$", "%1")
    return t
end
local nombres_veh: { [string]: { string } } = {}
local function nombre_vehiculo(modelo: string): (string, string)
    local c = nombres_veh[modelo]
    if c == nil then
        c = {
            etiqueta(N("VEHICLE::GET_DISPLAY_NAME_FROM_VEHICLE_MODEL", "u64->u32", modelo)),
            etiqueta(N("VEHICLE::_GET_VEHICLE_MAKE_NAME_HASH_FROM_MODEL", "u64->u32", modelo)),
        }
        if c[1] ~= "" then
            nombres_veh[modelo] = c
        end
    end
    return c[1], c[2]
end

local PROPS: { [string]: string } = {}
for _, e in ipairs(Datos.CARRIED_SPORT_MODELS or {}) do
    PROPS[string.upper(vise.mm3_64(e[1]))] = e[2]
end
for _, m in ipairs(Datos.WORKOUT_PROP_MODELS or {}) do
    PROPS[string.upper(vise.mm3_64(m))] = "Working Out"
end

-- Estado en directo: los nombres de los campos son los que entiende la libreria de textos
local live: { [string]: any } = {}
local function limpiar()
    live = {
        online = false, loading = false, initial_loading = false, paused = false, protagonist = "Unknown",
        together = false, together_in_vehicle = false, in_mission = false, in_cutscene = false, switching_char = false,
        in_vehicle = false, is_passenger = false, vehicle_model = "", vehicle_game_name = "", vehicle_game_make = "",
        speed_mph = 0, speed_kph = 0, activity = "On Foot", region = "Leonida", interior_id = 0, x = 0, y = 0, z = 0, altura = 0,
        wanted_level = 0, wasted = false, busted = false, in_shootout = false, in_melee = false, in_race = false, minigame = "",
        phone_open = false, on_call = false, phone_ringing = false, money = -1, clock_h = 0, clock_m = 0,
        weather_hash = 0, weather_next_hash = 0, weather_blend = -1, rain_level = -1,
        radio_station = "", radio_hash = 0, radio_track_hash = 0, radio_track_time = 0, radio_track_duration = 0, arma = 0, salud = -1,
    }
end
limpiar()

-- Lo de esta sesion (desde que abres el juego). Se conserva si el script se recarga.
local ses: { [string]: number } = {
    segundos = 0, km_vehiculo = 0, km_pie = 0, vmax = 0, vmax_aire = 0, altura_max = 0, muertes = 0, arrestos = 0,
    busquedas = 0, buscado_s = 0, estrellas_max = 0, vehiculos = 0, tiroteos = 0,
}
local hot: any = (vise :: any).hot
if type(hot) == "table" and type(hot.take) == "function" then
    local ok, g = pcall(hot.take)
    if ok and type(g) == "table" and type(g.ses) == "table" then
        for k in pairs(ses) do
            if type(g.ses[k]) == "number" then
                ses[k] = g.ses[k]
            end
        end
    end
end
if type(hot) == "table" and type(hot.keep) == "function" then
    pcall(hot.keep, function()
        return { ses = ses }
    end)
end

local reloj, t_todo, t_rapido, t_latido = 0.0, CADA_S, 0.0, 0.0
local tiroteo_s, ocio_s, ocio, ocio_x, ocio_y = 0.0, 0.0, "", 0.0, 0.0
local ped_actual: any, veh_actual: any = nil, nil
local px, py, pz = 0.0, 0.0, 0.0
local hay_pos = false
local ultimo_modelo, seq, firma_ant, vuelta = "", 0, "", 0

local function region_de(x: number, y: number, z: number): string
    local mejor, r = math.huge, ""
    for _, a in ipairs(Datos.REGION_ANCHORS) do
        local d = math.sqrt((x - a.x) ^ 2 + (y - a.y) ^ 2)
        if d <= a.radius and d < mejor then
            mejor, r = d, a.region
        end
    end
    if r ~= "" then
        return r
    elseif y < -6900 then
        return "Leonida Straits"
    elseif y < -4600 then
        return "Vice Keys"
    elseif y > 4200 then
        return "Northern Leonida"
    elseif x < -4200 and y > 1200 then
        return "Port Gellhorn"
    elseif x < -3500 then
        return "Grassrivers"
    elseif x > -1800 and y > -2400 and y < 2200 then
        return "Vice City"
    end
    return "Leonida"
end

local function animacion(ped: any, lista: any): string?
    for _, e in ipairs(lista) do
        if N("STREAMING::HAS_ANIM_DICT_LOADED", "u32->b", e.dict) == true then
            for _, c in ipairs(e.clips) do
                if N("ENTITY::IS_ENTITY_PLAYING_ANIM", "h,u32,u32,i32->b", ped, e.dict, c, 3) == true then
                    return e.label or "Working Out"
                end
            end
        end
    end
    return nil
end

local function objeto_en_mano(e: any): string?
    if not existe(e) then
        return nil
    end
    local m = N("ENTITY::GET_ENTITY_MODEL", "h->u64", e)
    return if type(m) == "string" then PROPS[string.upper(m)] else nil
end

-- Que esta haciendo a pie: minijuegos, deporte, gimnasio, tele, tatuajes...
local function actividad_a_pie(ped: any): string
    local m = N("ENTITY::GET_ENTITY_MODEL", "h->u64", ped)
    if (type(m) == "string" and string.upper(m) == "0X7FF67E392D62AF11") or (live.x < -8800 and live.y > -4500 and live.y < -1500) then
        return "Playing Tenebrae Lux (JoySystem)"
    end
    if N("SCRIPT::HAS_SCRIPT_WITH_NAME_HASH_LOADED", "u32->b", 0x77F08DCA) == true then
        return "Drone Racing"
    end
    local r: string? = Datos.SPORTS_WEAPON_BY_HASH[live.arma]
        or objeto_en_mano(N("WEAPON::GET_CURRENT_PED_WEAPON_ENTITY_INDEX", "h,i32->h", ped, 0))
        or objeto_en_mano(N("PED::_GET_FIRST_ENTITY_PED_IS_CARRYING", "h->h", ped))
        or objeto_en_mano(N("ENTITY::_GET_ENTITY_ATTACHED_TO_PED_LEFT_HAND", "h->h", ped))
        or objeto_en_mano(N("ENTITY::_GET_ENTITY_ATTACHED_TO_PED_RIGHT_HAND", "h->h", ped))
    if r ~= nil then
        return r
    end
    if N("PED::IS_PED_USING_ANY_SCENARIO", "h,b->b", ped, false) == true or N("TASK::PED_HAS_USE_SCENARIO_TASK", "h->b", ped) == true then
        local p = N("TASK::_GET_SCENARIO_POINT_PED_IS_USING", "h,b->h", ped, false)
        if p ~= nil and vise.native.handle_valid(p) then
            local t = N("TASK::_GET_SCENARIO_TYPE_OF_POINT", "h,i32->u32", p, 0)
            local o = N("TASK::_GET_SCENARIO_OVERRIDE_HASH", "h->u32", p)
            r = Datos.SCENARIO_ACTIVITY_BY_HASH[num(t)] or Datos.SCENARIO_ACTIVITY_BY_HASH[num(o)]
            if r ~= nil then
                return r
            end
        end
        for h, txt in pairs(Datos.SCENARIO_ACTIVITY_BY_HASH) do
            if N("PED::IS_PED_USING_SCENARIO_HASH", "h,u32->b", ped, h) == true then
                return txt
            end
        end
    end
    local v = num(N("ENTITY::GET_ENTITY_SPEED", "h->f32", ped))
    if live.interior_id > 0 and v < 0.6 and not live.in_cutscene then
        for _, h in ipairs(Datos.WATCHTV_SCENARIO_HASHES) do
            if N("PED::IS_PED_USING_SCENARIO_HASH", "h,u32->b", ped, h) == true then
                return "Watching TV"
            end
        end
    end
    -- lo mas caro (unas 100 animaciones) solo si esta casi quieto y una vez de cada dos
    if v < 1.8 and tiroteo_s <= 0 and vuelta % 2 == 0 and live.activity == "On Foot" and not live.phone_open then
        return animacion(ped, Datos.GYM_WORKOUT_ANIMS) or animacion(ped, Datos.PUNCHING_BAG_ANIMS) or animacion(ped, Datos.INTERACTION_ANIMS) or ""
    end
    return ""
end

local function radio(veh: any)
    live.radio_station, live.radio_hash, live.radio_track_hash, live.radio_track_time, live.radio_track_duration = "", 0, 0, 0, 0
    local suena = N("AUDIO::_GET_LOCAL_PLAYER_RADIO_IS_ON", "->b") == true
    local h = 0
    if veh ~= nil and N("AUDIO::_GET_ENTITY_RADIO_IS_ON", "h,b->b", veh, false) == true then
        suena = true
        h = num(N("AUDIO::_GET_ENTITY_RADIO_STATION", "h->u32", veh))
    end
    if not suena then
        return
    end
    if h == 0 then
        h = num(N("AUDIO::_GET_PLAYER_RADIO_STATION_HASH", "->u32"))
    end
    if h == RADIO_APAGADA then
        return
    end
    local nombre = Datos.RADIO_STATION_BY_HASH[h] or (if h ~= 0 then etiqueta(h) else "")
    if nombre == "" then
        nombre = Datos.RADIO_STATION_BY_INDEX[num(N("AUDIO::GET_PLAYER_RADIO_STATION_INDEX", "->i32"))] or ""
    end
    if nombre == "" then
        return
    end
    live.radio_station, live.radio_hash = nombre, h
    live.radio_track_hash = num(N("AUDIO::GET_CURRENT_TRACK_SOUND_NAME", "i32->u32", if h >= 0x80000000 then h - 0x100000000 else h))
    live.radio_track_time = red(num(N("AUDIO::_GET_CURRENT_TRACK_TIME", "u32->f32", h)), 0)
    live.radio_track_duration = red(num(N("AUDIO::_GET_CURRENT_TRACK_DURATION", "u32->f32", h)), 0)
end

local BUF = { buffer.create(16), buffer.create(16), buffer.create(16) }
local function tiempo_atmosferico()
    live.weather_hash = num(N("MISC::GET_PREV_WEATHER_TYPE_HASH_NAME", "->u32"))
    live.weather_next_hash = num(N("MISC::GET_NEXT_WEATHER_TYPE_HASH_NAME", "->u32"))
    live.rain_level = red(math.clamp(num(N("MISC::GET_RAIN_LEVEL", "->f32")), 0, 1), 2)
    buffer.writef32(BUF[3], 0, -1)
    N("MISC::GET_CURR_WEATHER_STATE", "buf,buf,buf->", BUF[1], BUF[2], BUF[3])
    local b = buffer.readf32(BUF[3], 0)
    live.weather_blend = if b == b and b >= 0 and b <= 1 then red(b, 2) else -1
end

local function dinero(ped: any)
    local inv = N("INVENTORY::_INVENTORY_GET_INVENTORY_ID_FROM_PED", "h->i32", ped)
    if type(inv) ~= "number" or inv == 0 or inv == -1 then
        return
    end
    -- efectivo que lleva encima; el total sale de la partida guardada
    local v = N("INVENTORY::_INVENTORY_GET_ITEM_QUANTITY_IN_PATHSET", "i32,u32,u32->i64", inv, 0x7C407083, 0x96F2DE61)
    if type(v) == "number" and v >= 0 then
        live.money = math.floor(v)
    end
end

local function toma()
    vuelta += 1
    if not vise.native.available() then
        live.online = false
        return
    end
    live.initial_loading = N("DLC::GET_IS_INITIAL_LOADING_SCREEN_ACTIVE", "->b") == true
    live.loading = N("DLC::GET_IS_LOADING_SCREEN_ACTIVE", "->b") == true
    local ped = if live.initial_loading or live.loading then nil else mi_personaje()
    if ped == nil then
        local ini, car = live.initial_loading, live.loading
        limpiar()
        live.initial_loading, live.loading, live.online = ini, car, car and not ini
        ped_actual, veh_actual, hay_pos = nil, nil, false
        return
    end
    ped_actual = ped
    live.online = true
    live.paused = N("MISC::_GET_PAUSE_STATE_FLAGS", "->b") == true
    local ch = N("PLAYER::_GET_PLAYER_CHARACTER_HASH", "i32->u32", 0)
    live.protagonist = if ch == JASON then "Jason" elseif ch == LUCIA then "Lucia" else "Unknown"
    live.interior_id = math.max(0, num(N("INTERIOR::GET_INTERIOR_FROM_ENTITY", "h->i32", ped)))
    live.in_cutscene = N("ANIMSCENE::_IS_CUTSCENE_PLAYING", "->b") == true
    live.region = region_de(live.x, live.y, live.z)
    live.arma = num(N("WEAPON::GET_SELECTED_PED_WEAPON", "h->u32", ped))
    local hp, mx = num(N("ENTITY::GET_ENTITY_HEALTH", "h->i32", ped)), num(N("ENTITY::GET_ENTITY_MAX_HEALTH", "h->i32", ped))
    live.salud = if mx > 0 then math.clamp(math.floor(hp * 100 / mx + 0.5), 0, 100) else -1

    -- vehiculo
    local veh = su_vehiculo(ped)
    veh_actual = veh
    live.in_vehicle, live.is_passenger = veh ~= nil, false
    if veh ~= nil then
        local m = N("ENTITY::GET_ENTITY_MODEL", "h->u64", veh)
        live.vehicle_model = if type(m) == "string" then string.upper(m) else ""
        live.vehicle_game_name, live.vehicle_game_make = nombre_vehiculo(live.vehicle_model)
        if live.vehicle_model ~= "" and live.vehicle_model ~= ultimo_modelo then
            ultimo_modelo = live.vehicle_model
            ses.vehiculos += 1
        end
        local cond = N("VEHICLE::GET_PED_IN_VEHICLE_SEAT", "h,i32->h", veh, -1)
        if cond ~= nil and cond ~= ped and existe(cond) then
            live.is_passenger = true
            live.activity = "Riding as Passenger"
        else
            local c = N("VEHICLE::GET_VEHICLE_CLASS", "h->i32", veh)
            if c == 15 or c == 16 then
                live.activity = "Flying"
            elseif c == 14 or N("PED::IS_PED_IN_ANY_BOAT", "h->b", ped) == true then
                live.activity = "Boating"
            elseif c == 13 then
                live.activity = "Cycling"
            elseif c == 8 or N("PED::IS_PED_ON_ANY_BIKE", "h->b", ped) == true then
                live.activity = "Riding"
            elseif live.z > 95 and live.speed_mph >= 25 then
                live.activity = "Flying"
            else
                live.activity = "Driving"
            end
        end
    else
        live.vehicle_model, live.vehicle_game_name, live.vehicle_game_make = "", "", ""
        if N("PED::IS_PED_SWIMMING_UNDER_WATER", "h->b", ped) == true then
            live.activity = "Diving"
        elseif N("PED::IS_PED_SWIMMING", "h->b", ped) == true then
            live.activity = "Swimming"
        elseif N("PED::IS_PED_IN_PARACHUTE_FREE_FALL", "h->b", ped) == true then
            live.activity = "Skydiving"
        elseif N("PED::GET_PED_PARACHUTE_STATE", "h->i32", ped) == 2 then
            live.activity = "Parachuting"
        else
            live.activity = "On Foot"
        end
    end

    -- Jason y Lucia juntos
    live.together, live.together_in_vehicle = false, false
    local otro = N("PLAYER::_GET_PARTNER_PED", "->h")
    if otro ~= nil and otro ~= ped and existe(otro) then
        if veh ~= nil and su_vehiculo(otro) == veh then
            live.together, live.together_in_vehicle = true, true
        else
            local ax, ay, az = posicion(otro)
            live.together = ax ~= nil and (ax - live.x) ^ 2 + (ay - live.y) ^ 2 + (az - live.z) ^ 2 <= 2025
        end
    end

    -- cambio de personaje, muerte, arresto y estrellas
    live.switching_char = false
    if not live.in_cutscene and N("STREAMING::IS_PLAYER_SWITCH_IN_PROGRESS", "->b") == true then
        local t = N("STREAMING::GET_PLAYER_SWITCH_TYPE", "->i32")
        live.switching_char = t == nil or t == 1 or t == 2 or t == 4 or t == 5 or (t == 3 and live.together)
    end
    local antes_m, antes_a, antes_b = live.wasted, live.busted, live.wanted_level
    live.wasted = N("ENTITY::IS_ENTITY_DEAD", "h->b", ped) == true or N("PLAYER::IS_PLAYER_DEAD", "i32->b", 0) == true
    live.busted = not live.wasted and N("PLAYER::IS_PLAYER_BEING_ARRESTED", "i32,b->b", 0, true) == true
    live.wanted_level = math.clamp(math.floor(num(N("PLAYER::GET_PLAYER_WANTED_LEVEL", "h->i32", ped))), 0, 6)
    if live.wasted and not antes_m then
        ses.muertes += 1
    end
    if live.busted and not antes_a then
        ses.arrestos += 1
    end
    if live.wanted_level > 0 and antes_b == 0 then
        ses.busquedas += 1
    end
    ses.estrellas_max = math.max(ses.estrellas_max, live.wanted_level)

    -- mision, carrera y movil
    local historia: any = (vise :: any).story
    if type(historia) == "table" and type(historia.is_mission_active) == "function" then
        local ok, a = pcall(historia.is_mission_active)
        if ok and type(a) == "boolean" then
            live.in_mission = a
        end
    end
    live.in_race = veh ~= nil and not live.paused and N("SCRIPT::HAS_SCRIPT_WITH_NAME_HASH_LOADED", "u32->b", 0x3B87E6A5) == true
    live.phone_open, live.on_call, live.phone_ringing = false, false, false
    local gui: any = (vise :: any).gameui
    if type(gui) == "table" and type(gui.phone) == "table" then
        if type(gui.phone.is_open) == "function" then
            local ok, a = pcall(gui.phone.is_open)
            live.phone_open = ok and a == true
        end
        if type(gui.phone.call_state) == "function" then
            local ok, c = pcall(gui.phone.call_state)
            if ok and type(c) == "table" and c.screen_registered ~= false then
                live.phone_ringing = type(c.state) == "string" and string.lower(c.state) == "ringing"
                live.on_call = c.is_on_call == true and live.phone_open
            end
        end
    end

    -- hora, tiempo, dinero y radio
    live.clock_h, live.clock_m = num(N("CLOCK::GET_CLOCK_HOURS", "->i32")), num(N("CLOCK::GET_CLOCK_MINUTES", "->i32"))
    if vuelta % 3 == 1 then
        tiempo_atmosferico()
        dinero(ped)
    end
    radio(veh)

    -- a pie: actividad, con unos segundos de gracia para que no parpadee
    live.in_shootout = tiroteo_s > 0
    live.in_melee = veh == nil and not live.in_shootout and N("PED::IS_PED_IN_MELEE_COMBAT", "h->b", ped) == true
    live.minigame = ""
    if veh == nil and not live.paused and not live.wasted and not live.busted and not live.in_cutscene then
        local a = actividad_a_pie(ped)
        if a ~= "" then
            ocio, ocio_s, ocio_x, ocio_y = a, 12.0, live.x, live.y
        elseif ocio_s > 0 and (live.x - ocio_x) ^ 2 + (live.y - ocio_y) ^ 2 > 36 then
            ocio_s = 0
        end
        live.minigame = if a ~= "" then a elseif ocio_s > 0 then ocio else ""
    else
        ocio_s = 0
    end
end

local function escribir()
    seq += 1
    live.seq, live.uptime_s, live.version, live.active, live.heartbeat_s = seq, math.floor(reloj), VERSION, true, LATIDO_S
    vise.storage.set("sesion", {
        segundos = math.floor(ses.segundos), km_vehiculo = red(ses.km_vehiculo, 2), km_pie = red(ses.km_pie, 2), vmax = math.floor(ses.vmax + 0.5),
        vmax_aire = math.floor(ses.vmax_aire + 0.5), altura_max = math.floor(ses.altura_max + 0.5), muertes = ses.muertes, arrestos = ses.arrestos,
        busquedas = ses.busquedas, buscado_s = math.floor(ses.buscado_s), estrellas_max = ses.estrellas_max, vehiculos = ses.vehiculos, tiroteos = ses.tiroteos,
    })
    vise.storage.set("live", live)
end

vise.on_tick(function(dt: number)
    local d = math.clamp(if dt > 0 then dt else 1 / 60, 0.001, 0.25)
    reloj += d
    t_todo += d
    t_rapido += d
    t_latido += d
    if t_rapido >= RAPIDO_S then
        local paso = t_rapido
        t_rapido = 0
        local ped = ped_actual
        if live.online and not live.paused and not live.loading and ped ~= nil and existe(ped) then
            ses.segundos += paso
            tiroteo_s, ocio_s = math.max(0, tiroteo_s - paso), math.max(0, ocio_s - paso)
            if live.wanted_level > 0 then
                ses.buscado_s += paso
            end
            local x, y, z = posicion(ped)
            if x ~= nil then
                live.x, live.y, live.z = red(x, 1), red(y, 1), red(z, 1)
                local m = math.sqrt((x - px) ^ 2 + (y - py) ^ 2 + (z - pz) ^ 2)
                -- un salto de mas de 120 m en medio segundo no es moverse: es un viaje rapido o un cambio de personaje
                if hay_pos and m < 120 and not live.in_cutscene and not live.switching_char then
                    if veh_actual ~= nil then
                        ses.km_vehiculo += m / 1000
                    else
                        ses.km_pie += m / 1000
                    end
                end
                px, py, pz, hay_pos = x, y, z, true
            end
            local v = 0.0
            if veh_actual ~= nil and existe(veh_actual) then
                v = math.clamp(num(N("ENTITY::GET_ENTITY_SPEED", "h->f32", veh_actual)), 0, 400)
                if not live.in_cutscene then
                    if live.activity == "Flying" then
                        ses.vmax_aire = math.max(ses.vmax_aire, v * 3.6)
                        ses.altura_max = math.max(ses.altura_max, z)
                    elseif live.activity ~= "Riding as Passenger" then
                        ses.vmax = math.max(ses.vmax, v * 3.6)
                    end
                end
            elseif live.arma ~= 0 and live.arma ~= SIN_ARMA and Datos.SPORTS_WEAPON_BY_HASH[live.arma] == nil then
                if N("PED::IS_PED_SHOOTING", "h->b", ped) == true then
                    if tiroteo_s <= 0 then
                        ses.tiroteos += 1
                    end
                    tiroteo_s = 12
                end
            end
            live.speed_kph, live.speed_mph = math.floor(v * 3.6 + 0.5), math.floor(v * 2.23694 + 0.5)
        end
    end
    if t_todo >= CADA_S then
        t_todo = 0
        toma()
        local firma = table.concat({
            tostring(live.online), tostring(live.paused), tostring(live.loading), live.protagonist, live.activity, live.vehicle_model, live.minigame, tostring(live.wanted_level),
            tostring(live.in_mission), tostring(live.in_cutscene), tostring(live.wasted), tostring(live.busted), tostring(live.in_shootout), live.radio_station,
            tostring(live.radio_track_hash), tostring(math.floor(live.x / 40)), tostring(math.floor(live.y / 40)), tostring(live.money), tostring(live.interior_id),
        }, "|")
        if firma ~= firma_ant or t_latido >= LATIDO_S then
            firma_ant, t_latido = firma, 0
            escribir()
        end
    end
end)

vise.on_unload(function(motivo: string)
    live.active = false
    pcall(function()
        vise.storage.set("live", live)
    end)
    vise.log("trekflax_gta6: parado (" .. tostring(motivo) .. ")")
end)

vise.log("trekflax_gta6 " .. VERSION .. ": en marcha")
