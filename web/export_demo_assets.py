import os
import time
from PIL import Image, ImageDraw, ImageFont

def generate_demo_gif():
    output_dir = os.path.dirname(os.path.abspath(__file__))
    gif_path = os.path.join(output_dir, "solvegate_demo.gif")

    width, height = 800, 450
    frames = []

    scenes = [
        ("SolveGate™ Enterprise", "by SolveUnsolved LLP", "Smart Industrial Gate & Access Intelligence", (15, 23, 42)),
        ("Security Control Tower", "Live Multi-Site Headcount Control", "Site 1: 1,245 | Site 2: 684 | In Transit: 18", (23, 54, 93)),
        ("Worker Movement Kiosk", "Green Pass Auto-Verification (GP1001)", "Immediate Gate Clearance Authorized • Zero Delay", (47, 117, 181)),
        ("Express Visitor Check-In", "Advance Pass Token (VP-7041)", "1-Tap Gate Entry Clearance in Under 2 Seconds", (56, 87, 35)),
        ("Covert Red-Flag Watchlist", "Silent Security Breach Alerts", "Discrete Visitor Capacity Code: ERR-SLOT-409", (192, 0, 0)),
        ("White-Label Customizer", "Configurable Subscriber SaaS Edition", "Powered by SolveUnsolved LLP • solvegate.ai", (15, 23, 42))
    ]

    for title, subtitle, detail, bg_color in scenes:
        # Create 10 frames per scene for smooth loop
        for f in range(5):
            img = Image.new('RGB', (width, height), color=bg_color)
            draw = ImageDraw.Draw(img)

            # Draw Card Box
            draw.rectangle([40, 40, width - 40, height - 40], outline=(255, 255, 255, 100), width=2)

            # Draw Title & Subtitle
            draw.text((60, 80), "SolveGate™ Enterprise", fill=(56, 189, 248))
            draw.text((60, 140), title, fill=(255, 255, 255))
            draw.text((60, 200), subtitle, fill=(203, 213, 225))
            draw.text((60, 260), detail, fill=(255, 255, 255))
            draw.text((60, 360), "Powered by SolveUnsolved LLP — solvegate.ai", fill=(148, 163, 184))

            frames.append(img)

    if frames:
        frames[0].save(
            gif_path,
            save_all=True,
            append_images=frames[1:],
            optimize=False,
            duration=600, # 600ms per frame
            loop=0
        )
        print(f"✓ Animated Product Demo GIF created successfully at: {gif_path}")

if __name__ == '__main__':
    generate_demo_gif()
