import { supabase } from "../config/supabaseClient";

export async function guardarProgreso(userId, senaDbId, scoreMatch, puntosRecompensa) {
  if (!userId || !senaDbId) return;

  try {
    // 1. Guardar en user_progress
    const { error: progError } = await supabase
      .from('user_progress')
      .insert([{
        user_id: userId,
        lesson_id: senaDbId,
        score: Math.round(scoreMatch),
        completed: true,
        completed_at: new Date().toISOString()
      }]);

    if (progError) {
      console.warn("No se pudo guardar el progreso (posible duplicado):", progError);
      // No cortamos la ejecución, intentamos dar los puntos de todas formas
    }

    // 2. Obtener puntos actuales del usuario
    const { data: userData, error: userError } = await supabase
      .from('users')
      .select('total_points')
      .eq('id', userId)
      .single();

    if (userError) throw userError;

    const puntosActuales = userData?.total_points || 0;
    const nuevosPuntos = puntosActuales + puntosRecompensa;

    // 3. Actualizar puntos totales
    const { error: updateError } = await supabase
      .from('users')
      .update({ total_points: nuevosPuntos })
      .eq('id', userId);

    if (updateError) throw updateError;

    return nuevosPuntos;
  } catch (error) {
    console.error("Error guardando progreso:", error);
  }
}

export async function obtenerPuntosTotales(userId) {
  if (!userId) return 0;
  try {
    const { data, error } = await supabase
      .from('users')
      .select('total_points')
      .eq('id', userId)
      .single();

    if (error) throw error;
    return data?.total_points || 0;
  } catch (error) {
    console.error("Error obteniendo puntos:", error);
    return 0;
  }
}
