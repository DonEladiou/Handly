export const TIPO = {
  ESTATICA: "estatica",
  DINAMICA: "dinamica",
};

export const MODALIDAD = {
  MANOS: "manos",
  ROSTRO: "rostro",
};

export const RUTA_TFJS = {
  [MODALIDAD.MANOS]: "/tfjs_model/model.json",
  [MODALIDAD.ROSTRO]: "/tfjs_model_rostro/model.json",
};

export function nombreLegible(id) {
  return id
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}
