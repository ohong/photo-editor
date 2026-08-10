import reflex as rx
from reflex_img_comparison_slider import img_comparison_slider

from .. import styles
from ..backend.generation import CopyLocalState, GeneratorState, copy_script
from ..components.options_ui import mobile_header
from ..components.react_zoom import image_zoom
from ..views.mobile_ui import mobile_ui
from ..views.sidebar import sidebar


def _image_upload() -> rx.Component:
    return rx.vstack(
        rx.upload(
            rx.vstack(
                rx.button("Select Image", color_scheme="blue", size="3"),
                rx.text("Or drag and drop an image here", size="2", color_scheme="gray"),
                spacing="2",
                align="center",
            ),
            id="upload1",
            border="1px dotted rgb(107,114,126)",
            padding="2em",
            multiple=False,
            accept={
                "image/*": [".png", ".jpg", ".jpeg", ".webp"]
            },
            max_files=1,
            disabled=False,
            # send files to backend as soon as they are dropped/selected
            on_drop=rx.upload_files(upload_id="upload1").as_event_spec(GeneratorState.handle_upload),
        ),
        rx.button(
            "Upload Files",
            on_click=rx.upload_files(upload_id="upload1").as_event_spec(GeneratorState.handle_upload),
            color_scheme="green",
            size="3",
        ),
        rx.button(
            "Clear Images",
            on_click=GeneratorState.clear_images,
            color_scheme="red",
            variant="outline",
            size="2",
        ),
        spacing="4",
        align="center",
        width="100%",
    )


def _replace_image_upload() -> rx.Component:
    return rx.vstack(
        rx.text("Replace Photo", weight="medium", size="3"),
        rx.upload(
            rx.hstack(
                rx.icon("refresh-cw", size=16),
                rx.text("Choose a different image", size="2", weight="medium"),
                spacing="2",
                align="center",
            ),
            id="replace-upload",
            border=styles.border,
            border_radius="0.75em",
            padding="0.9em 1.1em",
            width="100%",
            multiple=False,
            max_files=1,
            accept={
                "image/*": [".png", ".jpg", ".jpeg", ".webp"]
            },
            on_drop=rx.upload_files(upload_id="replace-upload").as_event_spec(
                GeneratorState.handle_upload
            ),
        ),
        rx.button(
            "Upload Replacement",
            on_click=rx.upload_files(upload_id="replace-upload").as_event_spec(
                GeneratorState.handle_upload
            ),
            color_scheme="gray",
            variant="outline",
            size="2",
            width="100%",
        ),
        rx.text(
            "Uploading a new photo replaces the current original and clears the previous edit.",
            size="1",
            color=rx.color("gray", 11),
        ),
        spacing="3",
        align="start",
        width="100%",
    )


def _editing_prompt() -> rx.Component:
    return rx.vstack(
        rx.text("Editing Instructions", weight="bold", size="4"),
        rx.text_area(
            placeholder="Enter your photo editing instructions (e.g., 'Remove the people in the background', 'Make the image brighter', 'Add more contrast')",
            value=GeneratorState.editing_prompt,
            on_change=GeneratorState.set_editing_prompt,
            width="100%",
            height="100px",
        ),
        rx.button(
            rx.cond(
                GeneratorState.is_editing,
                rx.hstack(rx.spinner(size="3"), "Editing...", spacing="2"),
                "Edit Image",
            ),
            on_click=GeneratorState.edit_image,
            disabled=GeneratorState.is_editing,
            color_scheme="violet",
            size="3",
            width="100%",
        ),
        spacing="3",
        width="100%",
    )


def _image_comparison() -> rx.Component:
    return rx.cond(
        GeneratorState.original_image & (GeneratorState.edited_image != "/default.webp"),
        rx.vstack(
            rx.text("Original vs Edited", weight="bold", size="4", align="center"),
            img_comparison_slider(
                rx.image(
                    src=GeneratorState.original_image,
                    slot="first",
                    **styles.image_props
                ),
                rx.image(
                    src=GeneratorState.edited_image,
                    slot="second",
                    **styles.image_props
                ),
            ),
            _replace_image_upload(),
            spacing="4",
            align="center",
            width="100%",
        ),
        rx.cond(
            GeneratorState.original_image,
            rx.vstack(
                rx.text("Original Image", weight="bold", size="4", align="center"),
                image_zoom(
                    rx.image(
                        src=GeneratorState.original_image,
                        **styles.image_props
                    )
                ),
                _replace_image_upload(),
                spacing="4",
                align="center",
                width="100%",
            ),
            _image_upload(),
        ),
    )


def _download_button():
    return rx.cond(
        GeneratorState.is_downloading,
        rx.icon_button(
            rx.spinner(size="3"),
            **styles.button_props,
            color_scheme="blue",
        ),
        rx.icon_button(
            rx.icon("download", size=20),
            **styles.button_props,
            color_scheme="gray",
            on_click=GeneratorState.download_image,
            disabled=~GeneratorState.original_image,
        ),
    )


def _copy_button():
    return rx.cond(
        CopyLocalState.value,
        rx.tooltip(
            rx.icon_button(
                rx.icon("clipboard-check", size=20),
                **styles.button_props,
                color_scheme="green",
            ),
            content="Copied",
            open=CopyLocalState.value,
            side="top",
        ),
        rx.icon_button(
            rx.icon("clipboard", size=20),
            **styles.button_props,
            color_scheme="gray",
            on_click=[copy_script(), GeneratorState.copy_image],
            disabled=~GeneratorState.original_image,
        ),
    )


@rx.page(
    "/",
    title="AI Photo Editor - Powered by Google Gemini",
    description="Edit photos using natural language commands with Google Gemini AI and Reflex",
)
def index():
    return rx.flex(
        CopyLocalState,
        sidebar(),
        mobile_header(),
        rx.center(
            rx.vstack(
                _image_comparison(),
                rx.cond(
                    GeneratorState.original_image,
                    rx.vstack(
                        _editing_prompt(),
                        rx.hstack(
                            _download_button(),
                            _copy_button(),
                            justify="end",
                            align="center",
                            width="100%",
                        ),
                        spacing="4",
                        width="100%",
                    ),
                ),
                max_width=styles.content_max_width,
                height="100%",
                align="center",
                spacing="6",
                id="image-ui",
            ),
            width="100%",
            height="100%",
            padding=["1em", "1em", "1em", "3em"],
        ),
        mobile_ui(),
        flex_direction=["column", "column", "column", "row"],
        position="relative",
        width="100%",
        height="100%",
        bg=rx.color("gray", 1),
    )
