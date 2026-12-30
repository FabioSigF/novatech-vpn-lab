-- Dissector do Wireshark para a mini-VPN (etapa 1).
-- Uso: wireshark -X lua_script:ferramentas/minivpn.lua captura.pcap
local p = Proto("minivpn", "mini-VPN NovaTech")
local tipos = { [1] = "Dados", [2] = "Keepalive" }

local f = p.fields
f.versao    = ProtoField.uint8("minivpn.versao", "Versão")
f.tipo      = ProtoField.uint8("minivpn.tipo", "Tipo", base.DEC, tipos)
f.reservado = ProtoField.uint16("minivpn.reservado", "Reservado", base.HEX)
f.emissor   = ProtoField.uint32("minivpn.emissor", "ID do emissor")
f.contador  = ProtoField.uint64("minivpn.contador", "Contador")

function p.dissector(buf, pinfo, tree)
    if buf:len() < 16 then return 0 end
    pinfo.cols.protocol = "MINIVPN"
    local t = tree:add(p, buf(0, 16))
    t:add(f.versao, buf(0, 1))
    t:add(f.tipo, buf(1, 1))
    t:add(f.reservado, buf(2, 2))
    t:add(f.emissor, buf(4, 4))
    t:add(f.contador, buf(8, 8))
    if buf(1, 1):uint() == 1 and buf:len() > 16 then
        Dissector.get("ip"):call(buf(16):tvb(), pinfo, tree)   -- o pacote IP escondido no túnel
    else
        pinfo.cols.info = "Keepalive da mini-VPN"
    end
    return buf:len()
end

DissectorTable.get("udp.port"):add(51820, p)
