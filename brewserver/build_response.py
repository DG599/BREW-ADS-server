import struct

def enc_record(id_str, name_str, flag=1):
    id_utf16 = id_str.encode('utf-16-le') + b'\x00\x00'
    name_utf16 = name_str.encode('utf-16-le') + b'\x00\x00'
    out = struct.pack('<I', len(id_utf16)) + id_utf16
    rec_len = 4 + len(name_utf16)
    out += struct.pack('<I', rec_len) + struct.pack('<I', flag) + name_utf16
    return out

body = enc_record("1", "Games") + enc_record("2", "Ringtones")
with open("responses/getCategoryList.txt", "wb") as f:
    f.write(body)
print("wrote", len(body), "bytes")