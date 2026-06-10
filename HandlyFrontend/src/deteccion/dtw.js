// Puerto 1:1 de calcular_dtw (geometria_avanzada.py): distancia DTW entre dos
// secuencias de vectores de ángulos, normalizada por la longitud de seq1.

function distanciaEuclidiana(a, b) {
  let suma = 0;
  for (let i = 0; i < a.length; i++) {
    const d = a[i] - b[i];
    suma += d * d;
  }
  return Math.sqrt(suma);
}

/**
 * seq1 y seq2 son arrays (o array-likes) de vectores numéricos del mismo
 * largo de componente (en este proyecto, (30,) ángulos por frame).
 */
export function calcularDtw(seq1, seq2) {
  const n = seq1.length;
  const m = seq2.length;

  const dtw = [];
  for (let i = 0; i <= n; i++) dtw.push(new Float64Array(m + 1).fill(Infinity));
  dtw[0][0] = 0;

  for (let i = 1; i <= n; i++) {
    for (let j = 1; j <= m; j++) {
      const costo = distanciaEuclidiana(seq1[i - 1], seq2[j - 1]);
      dtw[i][j] = costo + Math.min(dtw[i - 1][j], dtw[i][j - 1], dtw[i - 1][j - 1]);
    }
  }

  return dtw[n][m] / n;
}
