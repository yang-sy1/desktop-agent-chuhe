"""生成桌面图标 icon.ico：深色圆角方块 + 终端提示符「>_」，表示一个能下命令的 agent。"""
from PIL import Image, ImageDraw, ImageFont


def make_base(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # 垂直渐变背景（靛蓝 → 深蓝）
    top = (99, 102, 241)    # indigo-500
    bottom = (49, 46, 129)  # indigo-900
    radius = int(size * 0.20)
    margin = int(size * 0.03)
    box = [margin, margin, size - margin, size - margin]
    for y in range(box[1], box[3]):
        t = (y - box[1]) / max(1, box[3] - box[1] - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        d.line([(box[0], y), (box[2], y)], fill=(r, g, b, 255), width=1)
    # 圆角遮罩
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=radius, fill=255)
    img.putalpha(mask)

    # 顶部窗口条：三个圆点
    dot_r = int(size * 0.028)
    ybar = int(size * 0.20)
    for i, col in enumerate([(252, 165, 165), (253, 224, 71), (134, 239, 172)]):
        x = int(size * 0.20) + i * int(size * 0.10)
        d.ellipse([x - dot_r, ybar - dot_r, x + dot_r, ybar + dot_r], fill=col)

    # 终端提示符「>」+ 光标块
    prompt_color = (240, 240, 250)
    chev_w = int(size * 0.10)
    cx = int(size * 0.20)
    cy = int(size * 0.46)
    # 用粗线段画一个右箭头 chevron
    lw = max(3, int(size * 0.035))
    d.line([(cx, cy), (cx + chev_w, cy + int(chev_w * 1.1))], fill=prompt_color, width=lw)
    d.line([(cx + chev_w, cy + int(chev_w * 1.1)), (cx, cy + int(chev_w * 2.2))], fill=prompt_color, width=lw)
    # 光标下划线块
    cur_x = cx + chev_w + int(size * 0.07)
    cur_h = int(size * 0.16)
    d.rounded_rectangle(
        [cur_x, cy + int(chev_w * 2.2) - cur_h, cur_x + int(size * 0.06), cy + int(chev_w * 2.2)],
        radius=int(size * 0.02), fill=prompt_color,
    )
    return img


def main() -> None:
    base = make_base(256)
    base.save("icon.ico", format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("saved icon.ico")


if __name__ == "__main__":
    main()
