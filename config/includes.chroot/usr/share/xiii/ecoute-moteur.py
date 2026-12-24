# OS XIII — le moteur d'écoute de GUSTAVE, dans son propre programme : arrêté, il rend toute sa mémoire (environ 1 Go).
# Lancé par ecoute.py. Entrée : taille sur 4 octets, puis le son (16 kHz, une voie, 16 bits). Sortie : une ligne JSON par son.
# Application développée par Matthieu Lamotte.
import array, json, struct, sys
import sherpa_onnx
d, fils = sys.argv[1], int(sys.argv[2])
R = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d + "/encoder.int8.onnx", decoder=d + "/decoder.int8.onnx", joiner=d + "/joiner.int8.onnx", tokens=d + "/tokens.txt", num_threads=fils, model_type="nemo_transducer")
print(json.dumps({"pret": True}), flush=True)
while len(t := sys.stdin.buffer.read(4)) == 4:
    a = [x / 32768 for x in array.array("h", sys.stdin.buffer.read(struct.unpack("!I", t)[0]))]
    try: s = R.create_stream(); s.accept_waveform(16000, a); R.decode_stream(s); r = {"texte": s.result.text}
    except Exception as e: r = {"erreur": str(e)[:200]}
    print(json.dumps(r), flush=True)
