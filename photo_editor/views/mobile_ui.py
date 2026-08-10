import reflex as rx

from .. import styles
from ..components.options_ui import (
    editing_instructions,
    photo_editing_tips,
)


def mobile_ui():
    return rx.box(
        rx.vstack(
            rx.vstack(
                editing_instructions(),
                photo_editing_tips(),
                width="100%",
                height="100%",
                align_items="flex-start",
                padding="1em",
                spacing="6",
            ),
            width="100%",
            spacing="0",
        ),
        display=["block", "block", "block", "none"],
        width="100%",
        height="100%",
        bg=rx.color("gray", 2),
        border_top=styles.border,
    )
