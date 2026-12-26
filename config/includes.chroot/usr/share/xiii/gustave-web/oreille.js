/* GUSTAVE Web : le micro, lu par petits morceaux dans son propre fil. Rien n'est gardé ici ; oral.js décide de ce qui est une phrase. Application développée par Matthieu Lamotte. */
class Oreille extends AudioWorkletProcessor {
  constructor() { super(); this.m = new Float32Array(Math.round(sampleRate * .032)); this.n = 0; }
  process(E) { const x = E[0][0]; if (x) for (let i = 0; i < x.length; i++) { this.m[this.n++] = x[i]; if (this.n === this.m.length) { this.port.postMessage(this.m, [this.m.buffer]); this.m = new Float32Array(Math.round(sampleRate * .032)); this.n = 0; } } return true; }
}
registerProcessor("oreille", Oreille);
