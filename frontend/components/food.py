import base64
import streamlit as st
from PIL import Image
from common import ROOT


def artwork(soup=False):
    im = Image.open(ROOT / "assets/design.png")
    width = im.width / (3.52 if soup else 3.26)
    height = width / (1.1 if soup else 1.23)
    x = (im.width - width) * (0.96 if soup else 0.0295)
    y = (im.height - height) * (0.2 if soup else 0.159)
    st.image(im.crop((x, y, x + width, y + height)), width="stretch")


def picture(dish):
    with st.container(key="dish_picture"):
        if dish.get("image"):
            image = dish["image"]
            if image.startswith("data:image/jpeg;base64,"):
                image = base64.b64decode(image.split(",", 1)[1])
            st.image(image, width="stretch")
        elif dish["name"] == "돼지국밥":
            artwork(True)
        else:
            st.title(
                {
                    "한식": "🍚",
                    "중식": "🥟",
                    "일식": "🍱",
                    "양식": "🍝",
                    "아시안": "🍜",
                    "분식": "🍢",
                }.get(dish["category"], "🍽️")
            )
