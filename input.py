import pygame
import time

# Initialize Pygame and its joystick module
pygame.init()
pygame.joystick.init()

if pygame.joystick.get_count() == 0:
    print("No joystick detected. Please plug in your Logitech Extreme 3D Pro.")
    exit()

# Connect to the first detected joystick
joystick = pygame.joystick.Joystick(0)
joystick.init()
print(f"Connected to: {joystick.get_name()}")

try:
    while True:
        # Process internal Pygame events (required to update joystick state)
        pygame.event.pump()

        # 1. Read Axes (Values range from -1.0 to 1.0)
        # Typically: 0 = Roll (X), 1 = Pitch (Y), 2 = Yaw/Twist (Z), 3 = Throttle
        axes = [round(joystick.get_axis(i), 2) for i in range(joystick.get_numaxes())]

        # 2. Read Buttons (Returns 1 if pressed, 0 if not; indexed 0 to 11 for buttons 1-12)
        buttons = [joystick.get_button(i) for i in range(joystick.get_numbuttons())]

        # 3. Read Hat Switch (Returns a tuple (x, y) where values are -1, 0, or 1)
        hat = joystick.get_hat(0)

        print(f"Axes: {axes} | Buttons: {buttons} | Hat: {hat}")
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\nExiting...")
finally:
    pygame.quit()
