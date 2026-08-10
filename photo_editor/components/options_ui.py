import reflex as rx

from .. import styles
from ..backend.generation import GeneratorState


def sidebar_header() -> rx.Component:
    return rx.hstack(
        rx.link(
            rx.color_mode_cond(
                rx.image(src="/reflex_black.svg", height="1.15em", width="auto"),
                rx.image(src="/reflex_white.svg", height="1.15em", width="auto"),
            ),
            href="https://reflex.dev",
            is_external=True,
            padding="0",
        ),
        rx.spacer(),
        rx.color_mode.button(
            style={"padding": "0", "height": "1.15em", "width": "1.15em"},
        ),
        align="center",
        width="100%",
        border_bottom=styles.border,
        padding="1em",
    )


def mobile_header() -> rx.Component:
    return rx.hstack(
        rx.link(
            rx.color_mode_cond(
                rx.image(src="/reflex_black.svg", height="1em", width="auto"),
                rx.image(src="/reflex_white.svg", height="1em", width="auto"),
            ),
            href="https://reflex.dev",
            is_external=True,
            padding="0",
        ),
        rx.spacer(),
        rx.color_mode.button(
            style={"padding": "0", "height": "1.25em", "width": "1.25em"},
        ),
        display=["flex", "flex", "flex", "none"],
        justify="end",
        id="mobile-header",
        border_bottom=styles.border,
        align="center",
        width="100%",
        padding="1em",
    )


def editing_instructions() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon("wand", size=17, color=rx.color("violet", 9)),
            rx.text("AI Photo Editor", size="4", weight="bold"),
            spacing="2",
            align="center",
            width="100%",
        ),
        rx.text(
            "Transform your photos with natural language commands powered by Google Gemini AI.",
            size="2",
            color=rx.color("gray", 11),
        ),
        rx.vstack(
            rx.text("How to use:", size="3", weight="medium"),
            rx.unordered_list(
                rx.list_item("Upload an image"),
                rx.list_item("Describe your desired edit"),
                rx.list_item("Let AI transform your photo"),
                size="2",
                color=rx.color("gray", 11),
            ),
            spacing="2",
            align="start",
            width="100%",
        ),
        spacing="4",
        align="start",
        width="100%",
    )


def photo_editing_tips() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon("lightbulb", size=17, color=rx.color("amber", 9)),
            rx.text("Editing Commands", size="3", weight="medium"),
            spacing="2",
            align="center",
            width="100%",
        ),
        rx.vstack(
            rx.callout(
                "Remove the people in the background",
                icon="user-x",
                color_scheme="blue",
                size="1",
            ),
            rx.callout(
                "Make the image brighter and more vibrant",
                icon="sun",
                color_scheme="orange",
                size="1",
            ),
            rx.callout(
                "Add more contrast to the photo",
                icon="contrast",
                color_scheme="purple",
                size="1",
            ),
            rx.callout(
                "Apply a blur effect to the background",
                icon="circle",
                color_scheme="green",
                size="1",
            ),
            rx.callout(
                "Sharpen the details in the image",
                icon="focus",
                color_scheme="red",
                size="1",
            ),
            rx.callout(
                "Change the mood to be more dramatic",
                icon="palette",
                color_scheme="indigo",
                size="1",
            ),
            spacing="3",
            width="100%",
        ),
        rx.separator(),
        rx.vstack(
            rx.text("💡 Tips for better results:", size="2", weight="medium"),
            rx.unordered_list(
                rx.list_item("Be specific about what you want"),
                rx.list_item("Mention colors, objects, or areas"),
                rx.list_item("Try different phrasings if needed"),
                size="2",
                color=rx.color("gray", 11),
            ),
            spacing="2",
            align="start",
            width="100%",
        ),
        spacing="4",
        align="start",
        width="100%",
    )
