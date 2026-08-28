import { supabase } from "../config/supabaseClient";

const EXTENSIONES_IMAGEN = ["jpg", "jpeg", "png", "gif", "webp"];

let cache = null;
let inflight = null;

function esImagenUrl(url) {
  if (!url) return false;
  const limpia = url.split("?")[0].toLowerCase();
  return EXTENSIONES_IMAGEN.some((ext) => limpia.endsWith(`.${ext}`));
}

function mediaFallback(slug, signType, modality) {
  if (signType === "estatica" && modality === "manos") {
    return `/videos/${slug}.jpg`;
  }
  return `/videos/${slug}.mp4`;
}

function mapearSena(lesson) {
  const tipo = lesson.sign_type;
  const modalidad = lesson.modality;
  const media = lesson.media_url || mediaFallback(lesson.slug, tipo, modalidad);

  return {
    id: lesson.slug,
    db_id: lesson.id,
    puntos: lesson.reward_points ?? 0, // Toma estrictamente el valor de la base de datos
    nombre: lesson.title,
    tipo,
    modalidad,
    media,
    esImagen: esImagenUrl(media),
    descripcion: lesson.description ?? "",
  };
}

function mapearModulo(row) {
  const lessons = [...(row.lessons ?? [])].sort(
    (a, b) => (a.display_order ?? 0) - (b.display_order ?? 0)
  );

  return {
    id: row.slug,
    titulo: row.title,
    descripcion: row.description ?? "",
    disponible: row.is_available !== false,
    senas: lessons.map(mapearSena),
  };
}

export async function obtenerModulos() {
  if (cache) return cache;
  if (inflight) return inflight;

  inflight = (async () => {
    const { data, error } = await supabase
      .from("modules")
      .select(
        `
        slug,
        title,
        description,
        display_order,
        is_available,
        lessons (
          id,
          slug,
          title,
          description,
          sign_type,
          modality,
          media_url,
          display_order,
          reward_points
        )
      `
      )
      .order("display_order");

    if (error) throw error;

    cache = (data ?? [])
      .slice()
      .sort((a, b) => (a.display_order ?? 0) - (b.display_order ?? 0))
      .map(mapearModulo);

    return cache;
  })();

  try {
    return await inflight;
  } finally {
    inflight = null;
  }
}

export async function obtenerModulo(slug) {
  const modulos = await obtenerModulos();
  return modulos.find((m) => m.id === slug) ?? null;
}
