"""

Augments the DJI TELLO EDU DRONE

Upgrades:
- Keyboard Control
- Live Camera Feed

"""
import os
import math
from djitellopy import tello
import time
import camera
import cv2
import mediapipe as mp
import pygame


drone = tello.Tello()
drone.connect()

# Initialize pygame window
pygame.init()
win = pygame.display.set_mode((700, 480))
pygame.display.set_caption("Tello Camera")
clock = pygame.time.Clock()

global img
drone.streamon()
executed = False
frame_read = drone.get_frame_read()

timeout = 0
pTime = 0
cTime = 0

doHandDetection = False

movement_history = []
record_start_time = None

# Initialize coordinates (x, y, z) at takeoff
drone_coords = [0.0, 0.0, 0.0]  # x, y, z
drone_yaw = 0.0  # in degrees


def update_coords(coords, lr, fb, ud, yaw, speed_per_command=1):
    """
    Update global coordinates based on movement command and current yaw.
    lr: left/right, fb: forward/back, ud: up/down, yaw: current heading in degrees
    """
    # Convert yaw to radians
    yaw_rad = math.radians(yaw)
    # Calculate movement in global frame
    dx = lr * math.cos(yaw_rad) - fb * math.sin(yaw_rad)
    dy = lr * math.sin(yaw_rad) + fb * math.cos(yaw_rad)
    dz = ud
    coords[0] += dx * speed_per_command
    coords[1] += dy * speed_per_command
    coords[2] += dz * speed_per_command
    return coords


def getKey(keyName):
    ans = False
    for eve in pygame.event.get(): pass
    keyInput = pygame.key.get_pressed()
    myKey = getattr(pygame, 'K_{}'.format(keyName))
    #print('K_{}'.format(keyName))

    if keyInput[myKey]:
        ans = True
    pygame.display.update()
    return ans


def getKeyboardInput():
    lr, fb, ud, yv = 0, 0, 0, 0

    speed = 50
    yaw_sen = 2

    if getKey("LEFT"):
        lr = -speed
    elif getKey("RIGHT"):
        lr = speed

    if getKey("w"):
        fb = speed
    elif getKey("s"):
        fb = -speed

    if getKey("UP"):
        ud = speed
    elif getKey("DOWN"):
        ud = -speed

    if getKey("a"):
        yv = -speed
    elif getKey("d"):
        yv = speed

    if getKey("q"):
        drone.land()

    if getKey("e"):
        drone.takeoff()

    if getKey("z"):
        drone.flip_forward()
        time.sleep(1)

    if getKey("1"):
        pygame.quit()
        drone.streamoff()
        drone.end()
        drone.land()
        exit()

    if getKey("p"):
        try:
            path = "Images"
            cv2.imwrite(os.path.join(path, str(time.time()) + ".jpg"), img)
            print(f"Picture Taken: @{time.time()}.jpg")
            time.sleep(0.3)
        except Exception as e:
            print(f"Error taking picture: {e}")

    return [lr, fb, ud, yv]


while True:
    clock.tick(30)  # Limit to 30 FPS
    vals = getKeyboardInput()

    try:
        if drone.is_flying and vals != [0, 0, 0, 0]:
            drone.send_rc_control(vals[0], vals[1], vals[2], vals[3] * 2)
            executed = False
            # Update yaw if rotating
            # Assume vals[3] is yaw velocity, positive = right, negative = left
            # You may need to calibrate this value (degrees/frame)
            drone_yaw += vals[3] * 2 * (1/30)  # adjust multiplier for real-world yaw rate
            # Update coordinates using current yaw
            drone_coords = update_coords(drone_coords, vals[0], vals[1], vals[2], drone_yaw, speed_per_command=1/30)
            # Record movement if recording is active
        elif not executed:
            drone.send_rc_control(0, 0, 0, 0)
            executed = True
            time.sleep(0.05)
    except Exception as e:
        print(f"Drone command error: {e}")


    cTime = time.time()
    fps = 1 / (cTime - pTime) if cTime != pTime else 0
    pTime = cTime

    img = camera.framer(frame_read.frame, fps = fps)

    # Dsiplay battery life
    cv2.putText(img, f"Battery: {drone.get_battery()}", (2, 50), cv2.FONT_HERSHEY_PLAIN, 1, (255, 0, 255), 1)
    # Display coordinates and yaw
    cv2.putText(img, f"Coords: x={drone_coords[0]:.2f}, y={drone_coords[1]:.2f}, z={drone_coords[2]:.2f}, yaw={drone_yaw:.1f}",
                (2, 70), cv2.FONT_HERSHEY_PLAIN, 1, (0, 255, 0), 1)

    # Display with pygame
    surf = pygame.surfarray.make_surface(img.swapaxes(0, 1))
    win.blit(surf, (0, 0))
    pygame.display.update()

    if timeout == 150:
        break

pygame.quit()
drone.streamoff()
drone.end()