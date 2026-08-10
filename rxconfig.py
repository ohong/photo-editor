import reflex as rx

config = rx.Config(
    app_name="photo_editor",
    env_file=".env",
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
    ],
)
