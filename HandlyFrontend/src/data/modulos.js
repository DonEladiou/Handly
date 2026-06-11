// Catálogo estático de módulos y señas de práctica.
// Refleja exactamente dataset/senas_metadata.json (estáticas) y maestras/ (dinámicas)
// del proyecto de escritorio — no inventa agrupaciones nuevas.

export const TIPO = {
  ESTATICA: "estatica",
  DINAMICA: "dinamica",
};

export const MODALIDAD = {
  MANOS: "manos",
  ROSTRO: "rostro",
};

// Rutas TF.js servidas como assets estáticos (ver web/public/).
export const RUTA_TFJS = {
  [MODALIDAD.MANOS]: "/tfjs_model/model.json",
  [MODALIDAD.ROSTRO]: "/tfjs_model_rostro/model.json",
};

const descripciones = {
  letra_a: "Forma un puño cerrado con el pulgar apoyado al costado, como la letra A del alfabeto dactilológico.",
  letra_e: "Dobla los cuatro dedos hacia la palma con el pulgar extendido hacia el lado, formando la letra E.",
  letra_i: "Levanta solo el dedo meñique con los demás dedos cerrados en puño, representando la letra I.",
  letra_o: "Une las yemas de todos los dedos con el pulgar formando un círculo, como la letra O.",
  letra_u: "Extiende el dedo índice y el dedo meñique juntos hacia arriba con los demás dedos cerrados, representando la letra U.",
  enojado: "Frunce el ceño y tensa la mandíbula para expresar enojo.",
  normal: "Mantén una expresión facial neutra, relajada, sin gestos marcados.",
  sorprendido: "Abre bien los ojos y la boca, levantando las cejas, como gesto de sorpresa.",
  alegre: "Sonríe ampliamente levantando las mejillas para expresar alegría.",
  triste: "Baja las comisuras de la boca y frunce ligeramente el ceño para expresar tristeza.",
  cachai: "Comienza con el puño cerrado, extiendela simulando una garra y vuelve a la posición inicial.",
  chao: "Movimiento de despedida agitando la mano abierta de un lado a otro.",
  gracias: "Une ambos indices y pulgares frente al pecho simulando los eslabones de una cadena y muevelas ligeramente hacia adelante.",
  hola: "Lleva la mano abierta desde la sien hacia afuera, similar a un saludo militar",
};

export function nombreLegible(id) {
  return id
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

const EXTENSIONES_IMAGEN = ["jpg", "jpeg", "png", "gif", "webp"];

function sena(id, tipo, modalidad, extension = "mp4") {
  return {
    id,
    nombre: nombreLegible(id),
    tipo,
    modalidad,
    media: `/videos/${id}.${extension}`,
    esImagen: EXTENSIONES_IMAGEN.includes(extension.toLowerCase()),
    descripcion: descripciones[id] ?? "",
  };
}

export const MODULOS = [
  {
    id: "letras",
    titulo: "Vocales",
    descripcion: "Practica el alfabeto dactilológico de la LSCh, seña por seña.",
    disponible: true,
    senas: ["letra_a", "letra_e", "letra_i", "letra_o", "letra_u"].map((id) =>
      sena(id, TIPO.ESTATICA, MODALIDAD.MANOS, "jpg")
    ),
  },
  {
    id: "expresiones",
    titulo: "Expresiones",
    descripcion: "Practica expresiones faciales que forman parte del lenguaje de señas.",
    disponible: true,
    senas: ["alegre", "triste", "enojado", "sorprendido"].map((id) =>
      sena(id, TIPO.ESTATICA, MODALIDAD.ROSTRO)
    ),
  },
  {
    id: "palabras",
    titulo: "Palabras",
    descripcion: "Practica señas dinámicas de manos comparando tu movimiento con la seña de oro.",
    disponible: true,
    senas: ["hola", "chao", "gracias", "cachai"].map((id) =>
      sena(id, TIPO.DINAMICA, MODALIDAD.MANOS)
    ),
  },
];

export function obtenerModulo(moduloId) {
  return MODULOS.find((m) => m.id === moduloId);
}
