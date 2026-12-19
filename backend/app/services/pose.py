import cv2
import mediapipe as mp
import numpy as np

from .stgcn import ModelUnavailable


# MediaPipe (33 landmarks) → COCO (17 keypoints)
COCO_INDICES = [
    0, 2, 5, 7, 8,
    11, 12, 13, 14,
    15, 16, 23, 24,
    25, 26, 27, 28
]


def extract_pose_sequence(video_path):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        cap.release()
        raise ModelUnavailable("Cannot open video.")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    pose_results = []
    detected_frames = 0

    try:
        with mp.solutions.pose.Pose(
            static_image_mode=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        ) as pose:

            while True:
                success, frame = cap.read()

                if not success:
                    break

                rgb = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                result = pose.process(rgb)

                keypoints = np.zeros(
                    (1, 17, 2), dtype=np.float32
                )

                scores = np.zeros(
                    (1, 17), dtype=np.float32
                )

                if result.pose_landmarks:

                    detected_frames += 1

                    landmarks = result.pose_landmarks.landmark

                    for j, index in enumerate(COCO_INDICES):

                        lm = landmarks[index]

                        keypoints[0, j] = [
                            lm.x * width,
                            lm.y * height
                        ]

                        scores[0, j] = lm.visibility

                pose_results.append({
                    "keypoints": keypoints,
                    "keypoint_scores": scores
                })

    finally:
        cap.release()

    if not pose_results or detected_frames == 0:
        return [], (height, width)

    print("Total frames:", len(pose_results))
    print("Detected skeletons:", detected_frames)

    return pose_results, (height, width)