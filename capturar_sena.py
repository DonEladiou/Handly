import cv2
import os
import sys


def record_sign(sign_name: str, duration_frames: int = 30):
    output_dir = os.path.join("data", "videos", sign_name)
    os.makedirs(output_dir, exist_ok=True)

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    writer = None
    recording = False
    frames_recorded = 0
    countdown = 0
    COUNTDOWN_FRAMES = int(fps * 3)

    def next_output_path():
        existing = [f for f in os.listdir(output_dir) if f.endswith(".mp4")]
        n = len(existing) + 1
        return os.path.join(output_dir, f"{sign_name}-{n}.mp4")

    output_path = next_output_path()

    print(f"\nSeña: '{sign_name}'")
    print(f"  r  →  cuenta regresiva 3s y graba ({duration_frames} frames, ~{duration_frames/fps:.1f}s)")
    print(f"  q  →  salir\n")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        display = cv2.flip(frame.copy(), 1)

        if countdown > 0:
            countdown -= 1
            seconds_left = int(countdown / fps) + 1
            cv2.circle(display, (30, 30), 20, (0, 200, 255), -1)
            cv2.putText(
                display,
                f"Preparate... {seconds_left}",
                (60, 42),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2,
            )
            # Big centered number
            h_frame, w_frame = display.shape[:2]
            cv2.putText(
                display,
                str(seconds_left),
                (w_frame // 2 - 30, h_frame // 2 + 40),
                cv2.FONT_HERSHEY_SIMPLEX, 4.0, (0, 200, 255), 8,
            )
            if countdown == 0:
                writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
                recording = True
                frames_recorded = 0
                print(f"  Grabando → {output_path}")

        elif recording:
            writer.write(frame)
            frames_recorded += 1
            cv2.circle(display, (30, 30), 20, (25, 35, 240), -1)
            cv2.putText(
                display,
                f"Grabando {frames_recorded}/{duration_frames}",
                (60, 42),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (25, 35, 240), 2,
            )
            if frames_recorded >= duration_frames:
                writer.release()
                writer = None
                recording = False
                frames_recorded = 0
                saved = output_path
                output_path = next_output_path()
                print(f"  Guardado: {saved}")

        else:
            cv2.circle(display, (30, 30), 20, (245, 242, 226), -1)
            cv2.putText(
                display,
                "Listo — presiona 'r' para grabar",
                (60, 42),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (245, 242, 226), 2,
            )

        cv2.putText(
            display,
            f"Seña: {sign_name}  |  siguiente: {os.path.basename(output_path)}",
            (10, height - 12),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1,
        )

        cv2.imshow("Grabar seña de referencia", display)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("r") and not recording and countdown == 0:
            countdown = COUNTDOWN_FRAMES
        elif key == ord("q"):
            break

    if writer:
        writer.release()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sign_name = " ".join(sys.argv[1:])
    else:
        sign_name = input("Nombre de la seña (ej: Hola): ").strip()

    if not sign_name:
        print("Error: se necesita un nombre de seña.")
        sys.exit(1)

    record_sign(sign_name)
