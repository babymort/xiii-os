# OS XIII — chiffrer de bout en bout (AES-256-GCM) avec la bibliothèque OpenSSL que Python emploie déjà : rien à installer, sous Linux comme sous Windows et macOS.
#   sceller(cle, clair, pour) → texte      ouvrir(cle, texte, pour) → octets, ou ValueError si un seul bit a changé, si la clé n'est pas la bonne, ou si le message était destiné à autre chose
#   derive(cle, usage) → une clé propre à cet usage
# Le même format se lit dans un navigateur (WebCrypto) : 12 octets de départ, le texte chiffré, 16 octets de contrôle, en base64 pour adresses web. Application développée par Matthieu Lamotte.
import base64, ctypes, ctypes.util, functools, glob, hashlib, hmac, os, secrets, sys

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def un64(t): return base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))
def derive(cle, usage): return hmac.new(cle, usage.encode(), hashlib.sha256).digest()

@functools.lru_cache(1)
def _ssl():
    import _ssl                                                        # la charge en mémoire
    L = [x for d in ("DLLs", ".", "Library/bin") for x in glob.glob(os.path.join(sys.base_prefix, d, "libcrypto-*.dll"))] if sys.platform == "win32" else glob.glob(os.path.join(sys.base_prefix, "lib", "libcrypto.3.dylib")) if sys.platform == "darwin" else []
    for x in L + [None if sys.platform != "win32" else "", ctypes.util.find_library("crypto"), "libcrypto.so.3", "libcrypto.so.1.1"]:
        if x == "": continue
        try: b = ctypes.CDLL(x); b.EVP_aes_256_gcm.restype = b.EVP_CIPHER_CTX_new.restype = ctypes.c_void_p; break
        except (OSError, AttributeError, TypeError): b = None
    if not b: raise OSError("Le chiffrement n'est pas disponible sur ce PC")
    v, i, o = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p; b.EVP_CIPHER_CTX_free.argtypes = [v]; b.EVP_CIPHER_CTX_free.restype = None
    b.EVP_CipherInit_ex.argtypes = [v, v, v, o, o, i]; b.EVP_CipherUpdate.argtypes = [v, v, ctypes.POINTER(i), o, i]; b.EVP_CipherFinal_ex.argtypes = [v, v, ctypes.POINTER(i)]; b.EVP_CIPHER_CTX_ctrl.argtypes = [v, i, i, v]; return b

def _aes(cle, iv, x, pour, chiffre, marque=b""):
    assert len(cle) == 32 and len(iv) == 12; b = _ssl(); c = b.EVP_CIPHER_CTX_new(); n = ctypes.c_int(); s = ctypes.create_string_buffer(len(x) + 16)
    try:
        if b.EVP_CipherInit_ex(c, b.EVP_aes_256_gcm(), None, cle, iv, int(chiffre)) != 1 or b.EVP_CipherUpdate(c, None, ctypes.byref(n), pour, len(pour)) != 1: raise ValueError("Chiffrement impossible")
        if x and b.EVP_CipherUpdate(c, s, ctypes.byref(n), x, len(x)) != 1: raise ValueError("Chiffrement impossible")
        if not chiffre: b.EVP_CIPHER_CTX_ctrl(c, 0x11, 16, ctypes.create_string_buffer(marque, 16))
        if b.EVP_CipherFinal_ex(c, ctypes.byref(s, len(x)), ctypes.byref(n)) != 1: raise ValueError("Message abîmé, ou pas pour cette clé")
        r = s.raw[:len(x)]
        if not chiffre: return r
        t = ctypes.create_string_buffer(16); b.EVP_CIPHER_CTX_ctrl(c, 0x10, 16, t); return r + t.raw
    finally: b.EVP_CIPHER_CTX_free(c)

def sceller(cle, clair, pour): iv = secrets.token_bytes(12); return b64(iv + _aes(cle, iv, clair, pour.encode(), True))
def ouvrir(cle, texte, pour):
    try: b = un64(texte)
    except (ValueError, TypeError) as e: raise ValueError("Message illisible") from e
    if len(b) < 28: raise ValueError("Message illisible")
    return _aes(cle, b[:12], b[12:-16], pour.encode(), False, b[-16:])
