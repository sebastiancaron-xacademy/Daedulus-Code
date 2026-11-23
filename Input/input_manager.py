
import pygame
import matplotlib.pyplot as plt
import numpy as np
import time
import math

from Input import input as controller

# --------------------------------
# CONFIGURATION
# --------------------------------

DEBUG = True  # True = show UI and print, False = run silently

pygame.init()
pygame.joystick.init()

# --------------------------------
# THRUSTER ARRAY
# --------------------------------

# (X position, Y position, angle)
thruster_array = [
    (-1,  1,  45),
    ( 1,  1, 135),
    (-1, -1, -45),
    ( 1, -1, -135)
]

colors = ["blue", "green", "orange", "purple"]

# --------------------------------
# MATPLOTLIB
# --------------------------------

if DEBUG:
    plt.ion()

    fig = plt.figure(figsize=(10, 7))

    # Left thruster bar, robot visualization, right thruster bar
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 5, 1])

    ax_left = fig.add_subplot(gs[0, 0])
    ax = fig.add_subplot(gs[0, 1])
    ax_right = fig.add_subplot(gs[0, 2])
def draw_thruster_bar(bar_ax, value, title, color):

    bar_ax.clear()

    bar_ax.set_title(title, fontsize=12, fontweight="bold")
    bar_ax.set_xlim(-0.5, 0.5)
    bar_ax.set_ylim(-1.1, 1.1)

    bar_ax.axhline(0, color="black", linewidth=1)

    # Positive and negative thrust
    bar_ax.bar(
        0,
        value,
        width=0.5,
        color=color,
        alpha=0.8
    )

    bar_ax.set_xticks([])
    bar_ax.set_yticks([-1, -0.5, 0, 0.5, 1])

    bar_ax.grid(axis="y", alpha=0.3)

    bar_ax.text(
        0,
        1.05,
        f"{value:.2f}",
        ha="center",
        fontsize=11
    )
def draw_robot(thrusts, t3, t4):
    if not DEBUG:
        return

    ax.clear()

    ax.set_xlim(-3, 3)
    ax.set_ylim(-3, 3)
    ax.set_aspect("equal")
    ax.axis("off")

    total_fx = 0
    total_fy = 0
    total_torque = 0

    for i, (px, py, angle) in enumerate(thruster_array):

        force = thrusts[i]
        rad = math.radians(angle)

        fx = force * math.cos(rad)
        fy = force * math.sin(rad)

        total_fx += fx
        total_fy += fy

        total_torque += px * fy - py * fx

        ax.scatter(px, py, color=colors[i], s=60)

        ax.quiver(
            px, py,
            fx, fy,
            angles="xy",
            scale_units="xy",
            scale=1,
            color=colors[i],
            width=0.012
        )

    ax.quiver(
        0, 0,
        total_fx, total_fy,
        angles="xy",
        scale_units="xy",
        scale=1,
        color="red",
        width=0.025
    )

    magnitude = math.hypot(total_fx, total_fy)
    direction = math.degrees(math.atan2(total_fy, total_fx))

    ax.text(
        0, -2.5,
        f"Force: {magnitude:.2f} | "
        f"Direction: {direction:.1f}° | "
        f"Torque: {total_torque:.2f}",
        ha="center"
    )
    # Side thruster bars
    draw_thruster_bar(ax_left, t3, "Thruster 3", "orange")
    draw_thruster_bar(ax_right, t4, "Thruster 4", "purple")
    fig.canvas.draw_idle()
    plt.pause(0.001)


# --------------------------------
# MAIN LOOP
# --------------------------------

def get_managed_inputs():
        
        inputs = controller.read_input()

        axes = inputs["axes"]
        buttons = inputs["buttons"]
        hat = inputs["hat"]
        print(axes)
        # Rotation input
        barrel_roll=0
        not_barrel_roll=1
        if buttons[1]==1:
            barrel_roll=1
            not_barrel_roll=0

        speed=(-axes[3]+1)/2
        theta = -axes[2] * math.pi / 2 * not_barrel_roll
        hf = -axes[1]
        hb = axes[1]
        hl = buttons[2]
        hr = buttons[3]

        # Movement inputs
 # --------------------------------
        # MOVEMENT INPUTS (ORIGINAL)
        # --------------------------------

        t1 = -hf + hb + hl - hr
        t2 = -hf + hb - hl + hr

        old_t1 = t1
        old_t2 = t2

        t1 = old_t1 * math.cos(theta) - old_t2 * math.sin(theta)
        t2 = old_t1 * math.sin(theta) + old_t2 * math.cos(theta)

        t5 = hf - hb + hl - hr
        t6 = hf - hb + hr - hl

        # --------------------------------
        # SPECIAL ROTATION MODE
        # --------------------------------

        if speed < 0.05:

            # Rotate in place
            turn = axes[0] * buttons[1]

            t1 = turn
            t2 = turn
            t5 = -turn
            t6 = -turn

        else:

            # Original driving behavior
            t1 *= speed
            t2 *= speed
            t5 *= speed
            t6 *= speed

        # --------------------------------
        # SIDE THRUSTERS
        # --------------------------------

        t3 = hat[1]
        t4 = hat[1]

        t3 *= speed
        t4 *= speed

        thrusts = [t1, t2, t5, t6]

        # UI
        draw_robot(thrusts,t3,t4)

        # Console output
        if DEBUG:
            print(
                "Thrusters:",
                [t1,t2,t3,t4,t5,t6],
                "Rotation:",
                round(theta, 2)
            )

        return {"thruster_positions":[t1,t2,t3,t4,t5,t6],}
while True:
     get_managed_inputs()
     time.sleep(0.02)