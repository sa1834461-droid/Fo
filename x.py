#!/usr/bin/env python3
# gen.py — FF Guest Generator · All Regions · Region-Bound via ChooseRegion
# Saves: uid, password, name, region, account_id

import sys, os, json, time, uuid, random, asyncio, ssl, hmac, hashlib
import string, threading, base64
from datetime import datetime

import aiohttp
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

try:
    from aiohttp_socks import ProxyConnector
    HAS_SOCKS = True
except ImportError:
    HAS_SOCKS = False
    ProxyConnector = None

# ═══════════════════ COLORS ═══════════════════
class C:
    RESET='\033[0m'; BOLD='\033[1m'
    GREEN='\033[92m'; RED='\033[91m'; YELLOW='\033[93m'
    CYAN='\033[96m'; MAGENTA='\033[95m'; WHITE='\033[97m'; GREY='\033[90m'

_print_lock = threading.Lock()

def log(idx, color, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    with _print_lock:
        print(f"{C.GREY}[{ts}]{C.RESET} {C.BOLD}{color}[{idx:>02}]{C.RESET} {msg}", flush=True)

def log_ok(i,m):   log(i, C.GREEN,  f"✅ {m}")
def log_err(i,m):  log(i, C.RED,    f"❌ {m}")
def log_warn(i,m): log(i, C.YELLOW, f"⚠️  {m}")
def log_step(i,m): log(i, C.CYAN,   f"   {m}")
def log_proxy(i,m):log(i, C.CYAN,   f"🌐 {m}")

def banner():
    print(f"""{C.BOLD}{C.CYAN}
╔══════════════════════════════════════════════════╗
║   FREE FIRE  ·  GUEST GENERATOR  ·  ALL REGIONS  ║
║   ChooseRegion Bind  ·  IP Rotation  ·  FAST     ║
╚══════════════════════════════════════════════════╝{C.RESET}""")

# ═══════════════════ HARDCODED ENDPOINTS ═══════════════════
LOGIN_URL = "https://loginbp.ppmainecoonghj.com"

REGION_CLIENT_URL = {
    "BD":  "https://clientbp.ppmainecoonghj.com",
    "IND": "https://client.ind.freefiremobile.com",
    "ID":  "https://clientbp.ggpolarbear.com",
    "ME":  "https://clientbp.ppmainecoonghj.com",
    "PK":  "https://clientbp.ggpolarbear.com",
    "VN":  "https://clientbp.ggpolarbear.com",
    "TH":  "https://clientbp.ggpolarbear.com",
    "TW":  "https://clientbp.ggpolarbear.com",
    "RU":  "https://clientbp.ggpolarbear.com",
    "SG":  "https://clientbp.ggpolarbear.com",
    "SAC": "https://client.us.freefiremobile.com",
    "BR":  "https://client.us.freefiremobile.com",
    "US":  "https://client.us.freefiremobile.com",
    "NA":  "https://client.us.freefiremobile.com",
}

REGION_GOP_URL = {
    "BD":  "https://ffmconnect.ppmainecoonghj.com",
    "IND": "https://ffmconnect.ppmainecoonghj.com",
    "ID":  "https://ffmconnect.ggpolarbear.com",
    "ME":  "https://ffmconnect.ppmainecoonghj.com",
    "PK":  "https://ffmconnect.ggpolarbear.com",
    "VN":  "https://ffmconnect.ggpolarbear.com",
    "TH":  "https://ffmconnect.ggpolarbear.com",
    "TW":  "https://ffmconnect.ggpolarbear.com",
    "RU":  "https://ffmconnect.ggpolarbear.com",
    "SG":  "https://ffmconnect.ggpolarbear.com",
    "SAC": "https://ffmconnect.us.freefiremobile.com",
    "BR":  "https://ffmconnect.us.freefiremobile.com",
    "US":  "https://ffmconnect.us.freefiremobile.com",
    "NA":  "https://ffmconnect.us.freefiremobile.com",
}

REGION_LANG = {
    "ME":"ar","IND":"hi","ID":"id","VN":"vi","TH":"th","BD":"bn",
    "PK":"ur","TW":"zh","RU":"ru","SAC":"es","BR":"pt","NA":"pt",
    "SG":"pt","US":"pt",
}

# ═══════════════════ REGION IP RANGES ═══════════════════
REGION_IP_RANGES = {
    "BD": [
        ("103.226.184.0", "103.226.187.255"),
        ("103.4.120.0",   "103.4.123.255"),
        ("182.160.0.0",   "182.160.63.255"),
        ("103.60.6.0",    "103.60.7.255"),
        ("103.11.0.0",    "103.11.3.255"),
        ("203.76.108.0",  "203.76.111.255"),
        ("202.79.16.0",   "202.79.31.255"),
        ("203.112.192.0", "203.112.207.255"),
        ("27.147.128.0",  "27.147.191.255"),
        ("103.14.0.0",    "103.14.3.255"),
    ],
    "IND": [
        ("49.44.0.0",     "49.47.255.255"),
        ("49.36.0.0",     "49.36.255.255"),
        ("103.229.10.0",  "103.229.11.255"),
        ("106.51.0.0",    "106.51.255.255"),
        ("117.194.0.0",   "117.195.255.255"),
        ("122.176.0.0",   "122.176.255.255"),
    ],
    "ID": [
        ("103.10.64.0",   "103.10.67.255"),
        ("114.122.0.0",   "114.123.255.255"),
        ("110.136.0.0",   "110.137.255.255"),
        ("36.66.0.0",     "36.67.255.255"),
    ],
    "ME": [
        ("5.32.0.0",      "5.32.255.255"),
        ("37.104.0.0",    "37.104.255.255"),
        ("94.200.0.0",    "94.203.255.255"),
        ("176.29.0.0",    "176.29.255.255"),
    ],
    "PK": [
        ("39.32.0.0",     "39.63.255.255"),
        ("119.73.0.0",    "119.73.255.255"),
        ("203.81.0.0",    "203.81.255.255"),
    ],
    "VN": [
        ("113.160.0.0",   "113.161.255.255"),
        ("123.16.0.0",    "123.31.255.255"),
        ("171.224.0.0",   "171.255.255.255"),
    ],
    "TH": [
        ("49.228.0.0",    "49.231.255.255"),
        ("171.96.0.0",    "171.100.255.255"),
        ("184.22.0.0",    "184.22.255.255"),
    ],
    "TW": [
        ("1.160.0.0",     "1.175.255.255"),
        ("61.220.0.0",    "61.220.255.255"),
        ("111.250.0.0",   "111.251.255.255"),
    ],
    "RU": [
        ("95.24.0.0",     "95.24.255.255"),
        ("78.36.0.0",     "78.36.255.255"),
        ("91.122.0.0",    "91.122.255.255"),
    ],
    "SG": [
        ("116.12.0.0",    "116.12.255.255"),
        ("119.73.0.0",    "119.73.255.255"),
        ("175.156.0.0",   "175.156.255.255"),
    ],
    "SAC": [
        ("179.0.0.0",     "179.255.255.255"),
        ("186.0.0.0",     "186.255.255.255"),
        ("190.0.0.0",     "190.255.255.255"),
    ],
    "BR": [
        ("177.0.0.0",     "177.255.255.255"),
        ("189.0.0.0",     "189.255.255.255"),
        ("200.128.0.0",   "200.255.255.255"),
    ],
    "US": [
        ("8.0.0.0",       "8.255.255.255"),
        ("12.0.0.0",      "12.255.255.255"),
        ("24.0.0.0",      "24.255.255.255"),
    ],
    "NA": [
        ("8.0.0.0",       "8.255.255.255"),
        ("12.0.0.0",      "12.255.255.255"),
        ("24.0.0.0",      "24.255.255.255"),
    ],
}

REGION_DEFAULT_IP = {
    "BD": "202.136.89.205",
    "IND": "49.44.10.10",
    "ID": "103.10.66.10",
    "ME": "5.32.10.10",
    "PK": "39.45.10.10",
    "VN": "113.160.10.10",
    "TH": "49.228.10.10",
    "TW": "1.164.10.10",
    "RU": "95.24.10.10",
    "SG": "116.12.10.10",
    "SAC": "179.10.10.10",
    "BR": "177.10.10.10",
    "US": "8.10.10.10",
    "NA": "8.10.10.10",
}

REGION_CITY_STATE = {
    "BD": ("Dhaka", "C"),
    "IND": ("Mumbai", "MH"),
    "ID": ("Jakarta", "JK"),
    "ME": ("Riyadh", "R"),
    "PK": ("Karachi", "SD"),
    "VN": ("Hanoi", "HN"),
    "TH": ("Bangkok", "B"),
    "TW": ("Taipei", "T"),
    "RU": ("Moscow", "M"),
    "SG": ("Singapore", "S"),
    "SAC": ("Sao Paulo", "SP"),
    "BR": ("Sao Paulo", "SP"),
    "US": ("New York", "NY"),
    "NA": ("New York", "NY"),
}

def _ip_to_int(ip):
    p = ip.split(".")
    return (int(p[0])<<24) | (int(p[1])<<16) | (int(p[2])<<8) | int(p[3])

def _int_to_ip(n):
    return f"{(n>>24)&255}.{(n>>16)&255}.{(n>>8)&255}.{n&255}"

def get_region_ip(region):
    region = str(region).upper()
    ranges = REGION_IP_RANGES.get(region)
    if not ranges:
        return REGION_DEFAULT_IP.get(region, "202.136.89.205")
    lo, hi = random.choice(ranges)
    try:
        return _int_to_ip(random.randint(_ip_to_int(lo), _ip_to_int(hi)))
    except Exception:
        return REGION_DEFAULT_IP.get(region, "202.136.89.205")

def get_region_city_state(region):
    return REGION_CITY_STATE.get(str(region).upper(), ("Dhaka", "C"))

CLIENT_VERSION  = "1.132.21"
RELEASE_VERSION = "OB55"

# ═══════════════════ CRYPTO ═══════════════════
AES_KEY = bytes([89,103,38,116,99,37,68,69,117,104,54,37,90,99,94,56])
AES_IV  = bytes([54,111,121,90,68,114,50,50,69,51,121,99,104,106,77,37])
HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
API_KEY = HEX_KEY.encode()

KEYSTREAM = bytes([
    0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,
    0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,
    0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,
])

GGRE_RAW = bytes.fromhex(
    "47475245010101006d020000b260ee08e1f86b4c57f9c70f86bba26ed5d1436bcf52e142db3249d905eded"
    "757764991ca31a8373cdd26eab91b80f3f1f6f262f4f10b895d7b6937ddba30a27197453890e9da49373f"
    "736c679b8254e2f8e1623e91084a5fdd5374fe478ff99e010834553fddeb0bec4018d142e49df9bb236675"
    "b67e852f92a43586f7a7d4d0d7a197a1d4da32714dab4d069ad53214e2c33b3877420a12459738c4c619c"
    "bd815fa878bbd104776bb3e1ac7818d5397b04a666ac57f682763ff2df31bc2f846ddc7904f3dce1bda0c4"
    "b01f9698e9166f98c84f92640abe3f6317834a42e5c12573b46842c1a6ea8fe6ca9c006dca48a2087e1f98"
    "3dfb5692771e4a0b15b337ad669b1d08b40862b176bace5331b49a767375b1a8469012aa70a67b55fe71b7"
    "2478201d0b3ac7269c064c960361e92ee7ba8a42cc6b582bf9b965fb388fa9172ad44c4b073ac23c02080a"
    "6bcd106b691ffdf4c7cf71e42f2063fcf196e9bddc5e85be1fe5048eb1b31b460efbb46d76195eef9904c4"
    "cba326f2e17ff51fec17dd965aa06dadd4ab07d6966e4a7c38e8afd66dfde56c872bb87516a8f7313c797e"
    "4d80e5ad4a5f7afad95c1e0449254adae052e71a3fb98399f93ab30848e0d23252dd45e6fd41bc5fa7303d"
    "fb846a8fd713a0032a0b0ae96dfba1bbe41d20abd8099e2cb7fccc329d25bd153029139ef05d090a5093ea"
    "557693c0a8d491395b8a23ca844b3887dd5dfc29ac06f4b9be87883a793211b973465e2644c4f5de02b8ab"
    "01571401203fc2740423826858cc6da0194c195d27aac4ec4b9d23d506c1501d06440aca3fc180926d75d4"
    "a004d3dff21eb4ea1e8c86e6c9627248eff953e1d192d5c8efc006a7e512388ef2ebdb72ee3ad42d719f28"
    "e8f994e12ebf4c79f2ffe3abd7408ccd2236a7b89b2606247a732c10c4"
)

# ═══════════════════ PROTO ═══════════════════
def encode_varint(n):
    out = bytearray()
    if n < 0: n &= 0xFFFFFFFFFFFFFFFF
    while True:
        b = n & 0x7F; n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: return bytes(out)

def _pb_vi(f,v): return encode_varint((f<<3)|0) + encode_varint(v)

def _pb_ld(f,v):
    e = v.encode() if isinstance(v,str) else bytes(v)
    return encode_varint((f<<3)|2) + encode_varint(len(e)) + e

def create_proto(fields):
    out = bytearray()
    for f,v in fields.items():
        f = int(f) if isinstance(f,str) else f
        if isinstance(v,dict):   out += _pb_ld(f, create_proto(v))
        elif isinstance(v,list):
            for it in v:
                if isinstance(it,dict): out += _pb_ld(f, create_proto(it))
                elif isinstance(it,(bytes,bytearray)): out += _pb_ld(f,it)
                elif isinstance(it,str): out += _pb_ld(f,it)
                elif isinstance(it,bool): out += _pb_vi(f,int(it))
                elif isinstance(it,int): out += _pb_vi(f,it)
        elif isinstance(v,bool): out += _pb_vi(f,int(v))
        elif isinstance(v,int):  out += _pb_vi(f,v)
        elif isinstance(v,str):  out += _pb_ld(f,v)
        elif isinstance(v,(bytes,bytearray)): out += _pb_ld(f,v)
    return bytes(out)

def _enc_sorted(fields):
    out = b""
    for f in sorted(fields.keys()):
        v = fields[f]
        if isinstance(v,bool):  out += encode_varint((f<<3)|0) + encode_varint(int(v))
        elif isinstance(v,int): out += encode_varint((f<<3)|0) + encode_varint(v)
        elif isinstance(v,(str,bytes)):
            if isinstance(v,str): v = v.encode()
            out += encode_varint((f<<3)|2) + encode_varint(len(v)) + v
    return out

def decode_varint(data, off):
    r = s = 0
    while off < len(data):
        b = data[off]; r |= (b & 0x7F) << s; off += 1
        if not (b & 0x80): return r, off
        s += 7
    return None, off

def decode_pb(data):
    res = {}; off = 0; n = len(data)
    while off < n:
        hdr, off = decode_varint(data, off)
        if hdr is None: break
        fn = hdr >> 3; wt = hdr & 7
        if wt == 0:
            v, off = decode_varint(data, off)
            if v is not None: res[fn] = v
        elif wt == 2:
            ln, off = decode_varint(data, off)
            if ln is None: break
            val = data[off:off+ln]; off += ln
            try: res[fn] = val.decode('utf-8') or val.hex()
            except: res[fn] = decode_pb(val) or val.hex()
        elif wt == 1: off += 8
        elif wt == 5: off += 4
        else: break
    return res

def aes_enc(data):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(data,16))

def get_jwt_region(jwt):
    try:
        parts = jwt.split(".")
        if len(parts) != 3: return ""
        p2 = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(p2))
        return (payload.get("lock_region") or "").upper()
    except Exception:
        return ""

# ═══════════════════ PROXY POOL ═══════════════════
class ProxyPool:
    def __init__(self, proxies, rotate_per_request=False):
        self.all = list(proxies)
        self.good = list(proxies)
        self.bad = {}
        self.lock = asyncio.Lock()
        self.rotate_per_request = rotate_per_request
        self._rr = 0

    async def acquire(self):
        async with self.lock:
            if not self.good:
                now = time.time()
                self.good = [p for p in self.all if self.bad.get(p,0) < now]
                if not self.good: return None
            if self.rotate_per_request:
                self._rr = (self._rr + 1) % max(1, len(self.good))
                return self.good[self._rr]
            return random.choice(self.good)

    async def report_bad(self, proxy, cooldown=60):
        if not proxy: return
        async with self.lock:
            self.bad[proxy] = time.time() + cooldown
            if proxy in self.good:
                try: self.good.remove(proxy)
                except: pass

def load_proxies(path):
    if not path or not os.path.exists(path): return []
    out = []
    with open(path,"r",encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"): continue
            if "://" not in line: line = "http://" + line
            out.append(line)
    return out

def load_region_proxies(region):
    region = str(region).upper()
    region_file = f"proxies_{region}.txt"
    if os.path.exists(region_file):
        return load_proxies(region_file)
    return load_proxies("proxies.txt")

# ═══════════════════ HTTP ═══════════════════
_ssl_ctx = ssl.create_default_context()
_ssl_ctx.check_hostname = False
_ssl_ctx.verify_mode = ssl.CERT_NONE

def _session(proxy=None, timeout=20):
    if not proxy:
        return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout))
    if proxy.startswith("socks"):
        if not HAS_SOCKS:
            raise RuntimeError("socks needs: pip install aiohttp-socks")
        return aiohttp.ClientSession(
            connector=ProxyConnector.from_url(proxy, rdns=True, ssl=_ssl_ctx),
            timeout=aiohttp.ClientTimeout(total=timeout),
        )
    return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout))

async def _post(url, headers=None, data=None, proxy=None, timeout=20):
    sess = _session(proxy, timeout)
    try:
        kw = {"headers": headers, "data": data, "ssl": _ssl_ctx}
        if proxy and not proxy.startswith("socks"):
            kw["proxy"] = proxy
        async with sess.post(url, **kw) as r:
            return r.status, await r.read()
    finally:
        await sess.close()

# ═══════════════════ MISC ═══════════════════
def gen_sig(pl): return hmac.new(API_KEY, pl.encode(), hashlib.sha256).hexdigest()

def gen_password():
    return hashlib.sha256(
        (str(uuid.uuid4())+str(time.time())+str(random.random())).encode()
    ).hexdigest().upper()

def gen_name(prefix):
    sfx = ''.join(random.choices(string.ascii_uppercase + string.digits, k=3))
    return f"{prefix}_{sfx}"

# ═══════════════════ PAYLOAD (region-aware) ═══════════════════
def _base_fields(at, oid, pf, gv, lang, region):
    did = f"Google|{uuid.uuid4()}"
    client_ip = get_region_ip(region)
    city, state = get_region_city_state(region)
    return {
        3:  time.strftime("%Y-%m-%d %H:%M:%S"),
        4:  "free fire", 5: 1, 7: gv,
        8:  "Android OS 9 / API-28 (PPR1.180720.122/6736742)",
        9:  "Handheld", 10: "T-Mobile", 11: "WIFI",
        12: 1920, 13: 1080, 14: "240",
        15: "ARMv7 VFPv3 NEON | 2000 | 4", 16: 5950,
        17: "Adreno (TM) 540",
        18: "OpenGL ES 3.2 (4.5.0 Core Profile Context 25.8.1.250617)",
        19: did,
        20: client_ip,
        21: lang,
        22: oid, 23: str(pf), 24: "Handheld", 25: "asus ASUS_Z01QD",
        29: at, 30: 1, 41: "T-Mobile", 42: "WIFI",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 128886, 61: 112117, 62: 7998, 63: 5785,
        64: 118687, 65: 128886, 66: 118687, 67: 128886,
        73: int(pf),
        74: "/data/app/com.dts.freefireth-2F-SJwy_6QzjnrrYl1Jixg==/lib/arm64",
        76: 1,
        77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/com.dts.freefireth-2F-SJwy_6QzjnrrYl1Jixg==/base.apk",
        78: 3, 79: 2, 81: "64", 83: "2019121229", 85: 3,
        86: "OpenGLES2", 87: 4095, 88: int(pf),
        90: city, 91: state,
        92: 6305, 93: "android",
        94: "KqsHTysOIOWPdNUdAgvesxMvQHqlEOKYl+6lmKliH3a+IrPAVCqeWJt5iaaZuEO1yiS0BRhNBo8n7yMnw+W95wC2sBJ0KZM1Mhtdzwi3GjJ7pJ9r",
        95: 111207,
        96: '{"cur_rate":null,"support_etc2":false}',
        97: 1, 98: 1, 99: str(pf), 100: str(pf),
        102: bytes.fromhex("4a044014505e0c041e5058165c504d09103e58565850087a5b4c526b4d5154"),
        104: 78786, 105: 1,
        106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
        107: "1.7808b26c4b1c200c",
    }

def build_ml(at, oid, pf, gv, lang, region):
    return aes_enc(create_proto(_base_fields(at, oid, pf, gv, lang, region)))

# ═══════════════════ API ═══════════════════
async def do_register(password, gop_url, proxy=None):
    rp = {"app_id":100067,"client_type":2,"password":password,"source":2}
    pl = json.dumps(rp, separators=(',',':'))
    hdrs = {
        "User-Agent": f"GarenaMSDK/4.0.44(SM-E135F ;Android 14;en;GB;app {CLIENT_VERSION} 2019118525;)",
        "Authorization": f"Signature {gen_sig(pl)}",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
    }
    try:
        st, body = await _post(f"{gop_url}/api/v2/oauth/guest:register",
                               headers=hdrs, data=pl, proxy=proxy, timeout=20)
        if st != 200: return None, st
        d = json.loads(body.decode())
        if d.get("code") == 0: return d["data"]["uid"], 0
        return None, d.get("code",-1)
    except:
        return None, -2

async def do_token(uid, password, proxy=None):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    hdrs = {
        "Host":"100067.connect.garena.com",
        "User-Agent":"Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B)",
        "Content-Type":"application/x-www-form-urlencoded",
        "Accept-Encoding":"gzip, deflate, br","Connection":"close",
    }
    data = {"uid":str(uid),"password":password,"response_type":"token",
            "client_type":"2","client_secret":HEX_KEY,"client_id":"100067"}
    try:
        st, body = await _post(url, headers=hdrs, data=data, proxy=proxy, timeout=15)
        if st != 200: return None
        j = json.loads(body.decode())
        if j.get("open_id") and j.get("access_token"):
            return j["open_id"], j["access_token"], j.get("platform",4)
    except: pass
    return None

async def do_major_register(at, oid, name, gv, lang, proxy=None):
    f14 = bytes(ord(c) ^ KEYSTREAM[i%32] for i,c in enumerate(oid))
    fields = {1:name,2:at,3:oid,5:102000007,6:4,7:1,13:1,
              14:f14,15:lang,16:2,20:gv,21:1,22:GGRE_RAW}
    proto   = _enc_sorted(fields)
    payload = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(proto,16))
    url     = f"{LOGIN_URL}/MajorRegister"
    hdrs = {
        "Accept":"*/*","Authorization":"Bearer ",
        "Content-Type":"application/x-www-form-urlencoded",
        "ReleaseVersion": RELEASE_VERSION,
        "User-Agent":"UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA":"v1 1","X-GA-SV":str(int(time.time())),
        "X-Unity-Version":"2018.4.12f1",
    }
    try:
        st, content = await _post(url, headers=hdrs, data=payload, proxy=proxy, timeout=25)
        if st != 200 or not content: return None
        for off in [0,64,48,32,16]:
            if off >= len(content): continue
            try:
                r = decode_pb(content[off:])
                if r and 3 in r: return {str(k):{"data":v} for k,v in r.items()}
            except: pass
        return None
    except:
        return None

async def do_major_login(payload, proxy=None):
    url = f"{LOGIN_URL}/MajorLogin"
    hdrs = {
        "Accept":"*/*","Authorization":"Bearer ",
        "Content-Type":"application/x-www-form-urlencoded",
        "ReleaseVersion": RELEASE_VERSION,
        "User-Agent":"UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA":"v1 1","X-GA-SV":str(int(time.time())),
        "X-Unity-Version":"2018.4.12f1",
    }
    try:
        st, content = await _post(url, headers=hdrs, data=payload, proxy=proxy, timeout=20)
        if st != 200 or len(content) < 50: return None
        best = None; best_score = -1
        for off in [64,0,48,32,80,16,128,8,96,60,56,40,24,20,12,4]:
            if off >= len(content): continue
            try:
                c2 = decode_pb(content[off:])
                if not c2: continue
                cand = {str(k):{"data":v} for k,v in c2.items()}
                score = len(cand) + (100 if "8" in cand else 0) + (50 if "10" in cand else 0)
                if score > best_score: best = cand; best_score = score
                if "8" in cand and "10" in cand: break
            except: continue
        if not best or "8" not in best: return None
        return best
    except:
        return None

async def do_choose_region(region, jwt, proxy=None):
    payload = aes_enc(create_proto({1: str(region).upper()}))
    url = f"{LOGIN_URL}/ChooseRegion"
    hdrs = {
        "Accept-Encoding": "gzip",
        "Authorization":   f"Bearer {jwt}",
        "Connection":      "Keep-Alive",
        "Content-Type":    "application/x-www-form-urlencoded",
        "ReleaseVersion":  RELEASE_VERSION,
        "User-Agent":      "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA":            "v1 1",
        "X-GA-SV":         str(int(time.time())),
        "X-Unity-Version": "2018.4.12f1",
    }
    try:
        st, body = await _post(url, headers=hdrs, data=payload, proxy=proxy, timeout=15)
        return st, body
    except Exception:
        return None, b""

# ═══════════════════ CORE ═══════════════════
async def create_one(idx, region, prefix, pool, stats):
    pw       = gen_password()
    nickname = gen_name(prefix)
    lang     = REGION_LANG.get(region.upper(),"en")
    gop      = REGION_GOP_URL.get(region.upper(), REGION_GOP_URL["BD"])

    region_ip = get_region_ip(region)
    log_step(idx, f"region={region}  client_ip={region_ip}")

    proxy = await pool.acquire() if pool else None
    if proxy:
        log_proxy(idx, f"proxy {proxy[:45]}")

    # 1. register
    uid = None
    for attempt in range(4):
        uid, err = await do_register(pw, gop, proxy=proxy)
        if uid: break
        if err in (1006, 1005, 429):
            if proxy: await pool.report_bad(proxy)
            proxy = await pool.acquire() if pool else None
            wait = min(3.0 * (2**attempt), 15.0) + random.uniform(0,1)
            log_warn(idx, f"register limited, retry {wait:.1f}s")
            await asyncio.sleep(wait)
            continue
        log_err(idx, f"register failed (code={err})")
        if proxy: await pool.report_bad(proxy)
        stats["fail"] += 1
        return None
    if not uid:
        log_err(idx, "register exhausted")
        stats["fail"] += 1
        return None
    log_ok(idx, f"UID={uid}")

    # 2. token
    tok = None
    for attempt in range(3):
        tok = await do_token(uid, pw, proxy=proxy)
        if tok: break
        if proxy: await pool.report_bad(proxy)
        proxy = await pool.acquire() if pool else None
        await asyncio.sleep(1.5 * (attempt+1) + random.uniform(0,1))
    if not tok:
        log_err(idx, "token failed")
        stats["fail"] += 1
        return None
    oid, at, pf = tok
    log_ok(idx, f"token OK | platform={pf}")

    # 3. major register
    mr = None
    for attempt in range(3):
        mr = await do_major_register(at, oid, nickname, CLIENT_VERSION, lang, proxy=proxy)
        if mr: break
        await asyncio.sleep(2.0 * (attempt+1))
    if not mr:
        log_err(idx, "MajorRegister failed")
        if proxy: await pool.report_bad(proxy)
        stats["fail"] += 1
        return None
    log_ok(idx, f"MajorRegister OK | {nickname}")

    await asyncio.sleep(2.0)

    # 4. major login — first JWT
    res = None
    for attempt in range(3):
        payload = build_ml(at, oid, pf, CLIENT_VERSION, lang, region)
        res = await do_major_login(payload, proxy=proxy)
        if res and "8" in res: break
        res = None
        await asyncio.sleep(2.0 * (attempt+1))
    if not res:
        log_err(idx, "MajorLogin failed")
        if proxy: await pool.report_bad(proxy)
        stats["fail"] += 1
        return None

    def _extract_jwt(r):
        v = r.get("8", {})
        if isinstance(v, dict): return v.get("data") or ""
        return str(v or "")

    jwt1 = _extract_jwt(res)
    cur_region = get_jwt_region(jwt1)
    target_region = region.upper()
    log_ok(idx, f"login OK | jwt_region={cur_region or '?'} | target={target_region}")

    # 5. ChooseRegion — force bind if region differs
    if target_region != cur_region:
        log_step(idx, f"binding {cur_region or '?'} → {target_region}")
        cr_status, cr_body = await do_choose_region(target_region, jwt1, proxy=proxy)
        if cr_status == 200:
            log_ok(idx, f"ChooseRegion → {target_region} accepted")
            await asyncio.sleep(1.5)
            res2 = None
            for attempt in range(3):
                payload2 = build_ml(at, oid, pf, CLIENT_VERSION, lang, region)
                res2 = await do_major_login(payload2, proxy=proxy)
                if res2 and "8" in res2: break
                res2 = None
                await asyncio.sleep(1.5 * (attempt+1))
            if res2:
                jwt2 = _extract_jwt(res2)
                new_region = get_jwt_region(jwt2)
                if new_region == target_region:
                    log_ok(idx, f"✅ region confirmed: {target_region}")
                else:
                    log_warn(idx, f"region still {new_region or '?'} after ChooseRegion")
                res = res2
            else:
                log_warn(idx, "re-login failed after ChooseRegion, keeping original")
        else:
            log_warn(idx, f"ChooseRegion → {target_region} rejected (status={cr_status})")
    else:
        log_ok(idx, f"region already correct: {target_region}")

    # 6. Final account data
    final_jwt = _extract_jwt(res) if res else ""
    final_region = get_jwt_region(final_jwt) or target_region

    acc_id = str(uid)
    try:
        f1 = res.get("1", {}).get("data")
        if f1: acc_id = str(f1)
    except: pass

    account = {
        "uid":        str(uid),
        "password":   pw,
        "name":       nickname,
        "region":     final_region,
        "account_id": acc_id,
    }
    log_ok(idx, f"{C.BOLD}{C.GREEN}✔ CREATED{C.RESET} {nickname} | {uid} | {final_region}")
    stats["ok"] += 1
    return account

# ═══════════════════ BATCH HELPERS ═══════════════════
def load_existing(output):
    """Load already-saved accounts from JSON file (don't delete them)."""
    if os.path.exists(output):
        try:
            with open(output, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []

def save_accounts(output, all_accounts):
    """Write full account list (old + new) back to JSON."""
    with open(output, "w", encoding="utf-8") as f:
        json.dump(all_accounts, f, indent=2)

def print_batch_table(accounts, start_index=1):
    print(f"  {'#':>3}  {'UID':<14} {'PASSWORD':<16} {'NAME':<20} {'REGION':<7}")
    print(f"  {'─'*3}  {'─'*14} {'─'*16} {'─'*20} {'─'*7}")
    for i, a in enumerate(accounts, start_index):
        print(f"  {i:>3}  {a['uid']:<14} {a['password']:<16} "
              f"{C.BOLD}{a['name']:<20}{C.RESET} {a.get('region',''):<7}")
    print()

# ═══════════════════ RUNNER ═══════════════════
async def run_batch(batch_num, batch_size, region, prefix, pool, stats, threads, global_offset):
    """Run one batch of `batch_size` accounts concurrently."""
    print(f"\n{C.BOLD}{C.MAGENTA}{'═'*56}{C.RESET}")
    print(f"  {C.BOLD}{C.MAGENTA}📦 BATCH {batch_num}  ({batch_size} accounts){C.RESET}")
    print(f"{C.BOLD}{C.MAGENTA}{'═'*56}{C.RESET}\n")

    sem = asyncio.Semaphore(threads)
    results = [None] * batch_size

    async def worker(local_i):
        async with sem:
            with _print_lock:
                print(f"{C.GREY}{'─'*56}{C.RESET}")
            global_idx = global_offset + local_i + 1
            acc = await create_one(global_idx, region, prefix, pool, stats)
            if acc:
                results[local_i] = acc

    await asyncio.gather(*[worker(i) for i in range(batch_size)])
    return [r for r in results if r]

async def run_all(region, count, prefix, threads, proxies, output, rotate, batch_size=10):
    banner()
    print(f"\n  {C.BOLD}Region     :{C.RESET}  {C.CYAN}{region}{C.RESET}")
    print(f"  {C.BOLD}Total      :{C.RESET}  {C.CYAN}{count}{C.RESET}")
    print(f"  {C.BOLD}Batch size :{C.RESET}  {C.CYAN}{batch_size}{C.RESET}")
    print(f"  {C.BOLD}Prefix     :{C.RESET}  {C.CYAN}{prefix}{C.RESET}")
    print(f"  {C.BOLD}Threads    :{C.RESET}  {C.CYAN}{threads}{C.RESET}")
    print(f"  {C.BOLD}Proxies    :{C.RESET}  {C.CYAN}{len(proxies)}{C.RESET} {'(rotate)' if rotate else ''}")
    print(f"  {C.BOLD}Output     :{C.RESET}  {C.CYAN}{output}{C.RESET}")
    print(f"  {C.BOLD}Bind       :{C.RESET}  {C.MAGENTA}ChooseRegion → {region}{C.RESET}")

    # ── Load existing accounts so we never lose them ──
    all_accounts = load_existing(output)
    if all_accounts:
        print(f"\n  {C.YELLOW}📂 Loaded {len(all_accounts)} existing account(s) from {output}{C.RESET}")

    pool = ProxyPool(proxies, rotate_per_request=rotate) if proxies else None
    stats = {"ok": 0, "fail": 0}
    total_batches = (count + batch_size - 1) // batch_size  # ceil division

    t0 = time.time()
    remaining = count

    for batch_num in range(1, total_batches + 1):
        current_batch_size = min(batch_size, remaining)
        global_offset = (batch_num - 1) * batch_size

        batch_results = await run_batch(
            batch_num=batch_num,
            batch_size=current_batch_size,
            region=region,
            prefix=prefix,
            pool=pool,
            stats=stats,
            threads=threads,
            global_offset=global_offset,
        )

        # ── Print this batch's results ──
        if batch_results:
            print(f"\n  {C.BOLD}{C.GREEN}── Batch {batch_num} results ──{C.RESET}")
            print_batch_table(batch_results, start_index=len(all_accounts) + 1)

            # ── Append new accounts to existing list & save immediately ──
            all_accounts.extend(batch_results)
            save_accounts(output, all_accounts)
            print(f"  {C.GREEN}💾 Saved {len(all_accounts)} total account(s) → {output}{C.RESET}")
        else:
            print(f"\n  {C.RED}❌ Batch {batch_num}: no accounts created{C.RESET}")

        remaining -= current_batch_size

        # ── Short pause between batches (skip after last batch) ──
        if batch_num < total_batches:
            pause = 2.0
            print(f"\n  {C.GREY}⏳ Pausing {pause:.0f}s before next batch…{C.RESET}")
            await asyncio.sleep(pause)

    elapsed = time.time() - t0

    # ── Final summary ──
    print(f"\n{C.BOLD}{'═'*56}{C.RESET}")
    print(f"  {C.BOLD}📊 FINAL SUMMARY{C.RESET}")
    print(f"  {C.GREEN}✅ Created this run : {stats['ok']}{C.RESET}   "
          f"{C.RED}❌ Failed : {stats['fail']}{C.RESET}   "
          f"{C.CYAN}⏱  {elapsed:.1f}s{C.RESET}")
    print(f"  {C.BOLD}📁 Total in file    : {len(all_accounts)}{C.RESET}")
    print(f"  {C.GREEN}💾 Output           : {output}{C.RESET}")
    print(f"{C.BOLD}{'═'*56}{C.RESET}\n")

    return all_accounts

def ask(prompt, default=""):
    try:
        v = input(f"{C.CYAN}{prompt}{C.RESET} [{default}]: ").strip()
        return v if v else default
    except (EOFError, KeyboardInterrupt):
        print(); sys.exit(0)

def interactive():
    banner()
    print(f"\n  {C.BOLD}── Setup Wizard ──{C.RESET}\n")
    region  = ask("Enter region", "BD").upper()
    if region not in REGION_GOP_URL:
        print(f"  {C.YELLOW}Unknown region, defaulting to BD{C.RESET}")
        region = "BD"
    prefix  = ask("Enter name",   "JAN")
    count      = int(ask("Enter count (total accounts)", "4"))
    batch_size = int(ask("Enter batch size", "10"))
    threads    = int(ask("Enter threads", "5"))
    output     = ask("Output file", "accounts.json")

    use_proxy = ask("Use IP rotation? (y/n)", "n").lower() == "y"
    proxies = []
    rotate = False
    if use_proxy:
        mode = ask("Mode [1] auto-detect (proxies_<REGION>.txt) [2] custom file [3] tor", "1")
        if mode == "3":
            proxies = ["socks5://127.0.0.1:9050"]
            print(f"  {C.GREEN}→ Tor at socks5://127.0.0.1:9050{C.RESET}")
        elif mode == "1":
            proxies = load_region_proxies(region)
            src = f"proxies_{region}.txt" if os.path.exists(f"proxies_{region}.txt") else "proxies.txt"
            print(f"  {C.GREEN}→ {len(proxies)} proxies from {src}{C.RESET}")
            rotate = ask("Rotate per-request? (y/n)", "n").lower() == "y"
        else:
            pfile = ask("Proxy file", "proxies.txt")
            proxies = load_proxies(pfile)
            print(f"  {C.GREEN}→ {len(proxies)} proxies loaded{C.RESET}")
            rotate = ask("Rotate per-request? (y/n)", "n").lower() == "y"

    print()
    try:
        asyncio.run(run_all(
            region=region, count=count, prefix=prefix,
            threads=threads, proxies=proxies, output=output,
            rotate=rotate, batch_size=batch_size,
        ))
    except KeyboardInterrupt:
        print(f"\n{C.YELLOW}Stopped.{C.RESET}\n")

if __name__ == "__main__":
    interactive()


# ═══════════════════ WEB / BOT INTEGRATION ═══════════════════
_ACCOUNTS_FILE_LOCK = None

def _get_accounts_lock():
    global _ACCOUNTS_FILE_LOCK
    if _ACCOUNTS_FILE_LOCK is None:
        _ACCOUNTS_FILE_LOCK = asyncio.Lock()
    return _ACCOUNTS_FILE_LOCK

async def generate_accounts_async(
    count=4,
    region="BD",
    prefix="MARUF",
    threads=5,
    proxies=None,
    output_file="accounts.json",
    rotate=False,
    callback=None,
):
    """Async account generator for MARUF-FAST web system.
    Creates `count` accounts in `region`, saves/appends them to `output_file` (accounts.json),
    and returns the list of newly created account dicts.
    """
    region = str(region or "BD").upper()
    prefix = str(prefix or "MARUF").strip() or "MARUF"
    count = max(1, int(count))
    threads = max(1, min(int(threads), count))

    def _emit(msg):
        if callback:
            try:
                callback(msg)
            except Exception:
                pass

    pool = ProxyPool(proxies, rotate_per_request=rotate) if proxies else None
    stats = {"ok": 0, "fail": 0}
    sem = asyncio.Semaphore(threads)
    results = []
    res_lock = asyncio.Lock()

    _emit(f"[x.py] Starting generation: {count} account(s) | Region: {region} | Prefix: {prefix}")

    async def _worker(idx):
        async with sem:
            acc = await create_one(idx, region, prefix, pool, stats)
            if acc:
                async with res_lock:
                    results.append(acc)
                    done_n = len(results)
                _emit(f"[x.py] Generated {done_n}/{count}: {acc['name']} (UID: {acc['uid']}, Region: {acc['region']})")
            else:
                _emit(f"[x.py] Account #{idx} failed, retrying once...")
                acc2 = await create_one(idx, region, prefix, pool, stats)
                if acc2:
                    async with res_lock:
                        results.append(acc2)
                        done_n = len(results)
                    _emit(f"[x.py] Generated {done_n}/{count}: {acc2['name']} (UID: {acc2['uid']}, Region: {acc2['region']})")

    await asyncio.gather(*[_worker(i + 1) for i in range(count)])

    if results and output_file:
        async with _get_accounts_lock():
            existing = load_existing(output_file)
            existing_uids = {str(a.get("uid")) for a in existing if isinstance(a, dict)}
            added = 0
            for acc in results:
                if str(acc.get("uid")) not in existing_uids:
                    existing.append(acc)
                    existing_uids.add(str(acc.get("uid")))
                    added += 1
            save_accounts(output_file, existing)
            _emit(f"[x.py] Saved {added} new account(s) to {os.path.basename(output_file)} (Total: {len(existing)})")

    return results
