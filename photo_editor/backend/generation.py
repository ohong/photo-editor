import asyncio
import datetime
import io
import json
import logging
import os
import re
import uuid
from enum import Enum
from pathlib import Path

import google.generativeai as genai
from PIL import Image, ImageEnhance, ImageFilter
import reflex as rx
from reflex.config import get_config
from reflex.constants import Endpoint
import requests

DEFAULT_IMAGE = "/default.webp"
UPLOAD_URL_PREFIX = f"{get_config().api_url.rstrip('/')}{str(Endpoint.UPLOAD)}/"
API_TOKEN_ENV_VAR = "GEMINI_API_KEY"

CopyLocalState = rx._x.client_state(default=False, var_name="copying")

logger = logging.getLogger(__name__)


class ResponseStatus(Enum):
    STARTING = "starting"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"


class GeneratorState(rx.State):
    is_editing: bool = False
    original_image: str = ""
    edited_image: str = DEFAULT_IMAGE
    upload_files: list[str] = []
    is_downloading: bool = False
    editing_prompt: str = ""

    async def handle_upload(
        self,
        files: list[rx.UploadFile],
        upload_id: str | None = None,
        extra_headers: dict[str, str] | None = None,
    ):
        if not files:
            yield rx.toast.warning("No files were uploaded.")
            return

        upload_dir = rx.get_upload_dir()
        saved_files: list[Path] = []

        for uploaded_file in files:
            if not hasattr(uploaded_file, "read"):
                continue

            upload_data = await uploaded_file.read()
            raw_name = uploaded_file.filename or uploaded_file.name or ""
            safe_name = Path(raw_name).name or f"upload_{uuid.uuid4().hex}"
            target_path = upload_dir / safe_name

            if target_path.exists():
                stem = Path(safe_name).stem or "upload"
                suffix = Path(safe_name).suffix
                counter = 1
                while target_path.exists():
                    target_path = upload_dir / f"{stem}_{counter}{suffix}"
                    counter += 1

            with target_path.open("wb") as file_object:
                file_object.write(upload_data)

            saved_files.append(target_path)

        if not saved_files:
            yield rx.toast.error("Unable to process the uploaded file. Please try again.")
            return

        self.upload_files = [str(path) for path in saved_files]
        latest_file = saved_files[-1]
        self.original_image = self._build_uploaded_url(latest_file.name)
        self.edited_image = DEFAULT_IMAGE

        if upload_id:
            yield rx.clear_selected_files(upload_id)

        yield rx.toast.success("Image uploaded successfully!")

    @rx.event(background=True)
    async def edit_image(self):
        try:
            api_token = os.getenv(API_TOKEN_ENV_VAR)
            if not api_token:
                yield rx.toast.warning(
                    "No Gemini API key found. Please set GEMINI_API_KEY environment variable."
                )
                return

            if not self.original_image:
                yield rx.toast.warning("Please upload an image first")
                return

            if not self.editing_prompt.strip():
                yield rx.toast.warning("Please enter an editing instruction")
                return

            async with self:
                self.is_editing = True
                yield

            # Configure Gemini
            genai.configure(api_key=api_token)
            model_name = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash-image-preview')
            model = genai.GenerativeModel(model_name)

            # Load and prepare the image
            image_path = self._get_local_image_path()
            if image_path is None or not image_path.exists():
                raise FileNotFoundError(f"Unable to locate image {self.original_image}")

            operations, debug_info = await asyncio.to_thread(
                self._request_edit_operations,
                model,
                image_path,
                self.editing_prompt,
            )

            edited_bytes = await asyncio.to_thread(
                self._apply_operations_to_path,
                image_path,
                operations,
            )

            edited_pil = Image.open(io.BytesIO(edited_bytes))

            # Save the edited image
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            edited_filename = f"edited_{timestamp}.png"
            edited_path = rx.get_upload_dir() / edited_filename
            edited_pil.save(edited_path)
            edited_pil.close()

            async with self:
                self.edited_image = self._build_uploaded_url(edited_filename)
                self.is_editing = False

            yield rx.toast.success("Image edited successfully!")
            try:
                debug_payload = json.loads(json.dumps(debug_info, default=str))
            except Exception:
                debug_payload = {key: str(value) for key, value in debug_info.items()}
            yield rx.console_log(debug_payload)

        except Exception as e:
            async with self:
                self.is_editing = False
            yield rx.toast.error(f"Error editing image: {e}")


    def _build_uploaded_url(self, filename: str) -> str:
        return f"{UPLOAD_URL_PREFIX}{filename}"

    def _get_local_image_path(self) -> Path | None:
        if self.upload_files:
            candidate_path = Path(self.upload_files[-1])
            if candidate_path.exists():
                return candidate_path

        if self.original_image.startswith(UPLOAD_URL_PREFIX):
            local_name = self.original_image[len(UPLOAD_URL_PREFIX) :]
            return rx.get_upload_dir() / local_name

        return None

    def _request_edit_operations(
        self,
        model: genai.GenerativeModel,
        image_path: Path,
        user_prompt: str,
    ) -> tuple[list[dict], dict]:
        """Request a structured edit plan from Gemini."""
        instructions = (
            "You are an expert photo editor. Determine the adjustments needed to satisfy the user's request. "
            "Respond using ONLY newline-separated operations in the exact format `<action>: <decimal value>`. "
            "Valid actions are brightness, contrast, color, sharpness, blur, and rotate. "
            "Omit any action that should remain unchanged. Use values that lead to clearly noticeable changes. "
            "Example response: `brightness: 1.35`\n`contrast: 0.8`. Do not include explanations or additional text."
        )

        generation_config = genai.GenerationConfig(temperature=0.4)

        stripped_prompt = user_prompt.strip()
        prompt_sections = [
            instructions,
            "IMAGE CONTEXT: Review the attached photo.",
            f"USER REQUEST: {stripped_prompt}",
            "Return only the operations that should be applied to satisfy the user.",
        ]
        combined_prompt = "\n\n".join(prompt_sections)

        plan_text = ""
        response = None
        primary_response = None
        fallback_response = None
        fallback_used = False

        with Image.open(image_path) as image:
            image = image.convert("RGB")
            try:
                response = model.generate_content(
                    [*prompt_sections, image],
                    generation_config=generation_config,
                )
                primary_response = response
                plan_text = self._extract_response_text(response).strip()

                if not plan_text:
                    fallback_prompt = (
                        "List only the photo editing operations needed to fulfil the user's request. "
                        "Use the exact format `<action>: <decimal value>` per line."
                    )
                    fallback_used = True
                    response = model.generate_content(
                        [fallback_prompt, f"Request: {stripped_prompt}", image],
                        generation_config=generation_config,
                    )
                    fallback_response = response
                    plan_text = self._extract_response_text(response).strip()
            finally:
                image.close()

        if not plan_text:
            feedback = getattr(response, "prompt_feedback", None)
            feedback_reason = getattr(feedback, "block_reason", None)
            if feedback_reason:
                raise ValueError(
                    "Gemini declined to provide an edit plan (block reason: "
                    f"{feedback_reason})."
                )
            raise ValueError("Gemini returned an empty edit plan.")

        cleaned_ops: list[dict] = []
        for raw_line in plan_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            # Remove common bullet/numbering characters Gemini may include.
            line = line.lstrip("-*•\u2022\t ")
            if not line:
                continue

            if ":" in line:
                action_raw, value_raw = line.split(":", 1)
            elif "=" in line:
                action_raw, value_raw = line.split("=", 1)
            else:
                parts = line.split(None, 1)
                if len(parts) != 2:
                    continue
                action_raw, value_raw = parts

            action_label = self._normalize_action_label(action_raw)
            if not action_label:
                continue

            numeric_value, is_percent = self._extract_numeric_value(value_raw)
            if numeric_value is None:
                continue

            mapped = self._map_action_to_operation(action_label, numeric_value)
            if mapped is None:
                continue

            if is_percent:
                mapped = self._apply_percent_hint(mapped, numeric_value)

            cleaned_ops.append(mapped)

        if not cleaned_ops:
            raise ValueError(
                "Gemini did not supply any recognizable edit operations. Please refine the prompt."
            )

        debug_payload = {
            "request_prompt": combined_prompt,
            "request_sections": prompt_sections,
            "fallback_used": fallback_used,
            "response_plan_text": plan_text,
            "original_prompt": stripped_prompt,
        }

        debug_payload["primary_response"] = self._serialize_response(primary_response)
        if fallback_response is not None:
            debug_payload["fallback_response"] = self._serialize_response(
                fallback_response
            )

        logger.info("Gemini request prompt:\n%s", combined_prompt)
        logger.info("Gemini plan text:\n%s", plan_text or "<empty>")

        return cleaned_ops, debug_payload

    def _apply_operations_to_path(
        self,
        image_path: Path,
        operations: list[dict],
    ) -> bytes:
        """Apply planned operations to the source image and return PNG bytes."""
        with Image.open(image_path) as image:
            image = image.convert("RGB")
            try:
                edited_image = self._apply_operation_sequence(image, operations)
            finally:
                image.close()

        buffer = io.BytesIO()
        edited_image.save(buffer, format="PNG")
        edited_image.close()
        buffer.seek(0)
        return buffer.read()

    def _apply_operation_sequence(
        self,
        image: Image.Image,
        operations: list[dict],
    ) -> Image.Image:
        edited = image.copy()

        for op in operations:
            action = op.get("action")
            if not isinstance(action, str):
                continue
            action = action.lower()

            if action == "brightness":
                factor = self._normalize_factor(op.get("factor", 1.0))
                if factor is not None:
                    edited = ImageEnhance.Brightness(edited).enhance(factor)
            elif action == "contrast":
                factor = self._normalize_factor(op.get("factor", 1.0))
                if factor is not None:
                    edited = ImageEnhance.Contrast(edited).enhance(factor)
            elif action == "color":
                factor = self._normalize_factor(op.get("factor", 1.0))
                if factor is not None:
                    edited = ImageEnhance.Color(edited).enhance(factor)
            elif action == "sharpness":
                factor = self._normalize_factor(op.get("factor", 1.0), min_value=0.0, max_value=5.0)
                if factor is not None:
                    edited = ImageEnhance.Sharpness(edited).enhance(factor)
            elif action == "blur":
                radius = self._clamp_float(op.get("radius", 0.0), 0.0, 15.0)
                if radius > 0.3:
                    edited = edited.filter(ImageFilter.GaussianBlur(radius=radius))
            elif action == "rotate":
                degrees = self._clamp_float(op.get("degrees", 0.0), -180.0, 180.0)
                if degrees:
                    edited = edited.rotate(degrees, expand=True)

        return edited

    @staticmethod
    def _clamp_float(value: float | int, minimum: float, maximum: float) -> float:
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            numeric = minimum
        return max(minimum, min(maximum, numeric))

    @staticmethod
    def _extract_response_text(response) -> str:
        text_chunks: list[str] = []

        raw_result = getattr(response, "_result", None)
        if raw_result is not None:
            candidates = getattr(raw_result, "candidates", [])
            for candidate in candidates:
                content = getattr(candidate, "content", None)
                if not content:
                    continue
                for part in getattr(content, "parts", []):
                    part_text = getattr(part, "text", "")
                    if part_text:
                        text_chunks.append(part_text)

        if not text_chunks:
            try:
                direct_text = getattr(response, "text", None)
            except ValueError:
                direct_text = None
            if isinstance(direct_text, str) and direct_text.strip():
                text_chunks.append(direct_text)

        return "\n".join(text_chunks)

    @staticmethod
    def _map_action_to_operation(action: str, numeric_value: float) -> dict | None:
        action = action.strip().lower().replace("-", "_")
        action = re.sub(r"[^a-z0-9_]", "", action)

        if action in {"brightness", "brightness_adjust", "lightness", "exposure"} or action.endswith("_brightness"):
            return {"action": "brightness", "factor": numeric_value}
        if action in {"contrast", "contrast_adjust"} or action.endswith("_contrast"):
            return {"action": "contrast", "factor": numeric_value}
        if action in {"color", "colour", "saturation", "vibrance"} or "color" in action or "colour" in action:
            return {"action": "color", "factor": numeric_value}
        if action in {"sharpness", "sharpen", "clarity"} or action.endswith("sharpness"):
            return {"action": "sharpness", "factor": numeric_value}
        if action in {"blur", "blur_radius", "gaussian_blur"} or "blur" in action:
            return {"action": "blur", "radius": abs(numeric_value)}
        if action in {"rotate", "rotation", "rotate_degrees", "angle"} or "rotate" in action or action.endswith("angle"):
            return {"action": "rotate", "degrees": numeric_value}

        return None

    @staticmethod
    def _normalize_action_label(label: str) -> str:
        cleaned = label.strip().lower()
        if not cleaned:
            return ""
        cleaned = cleaned.replace("-", " ")
        cleaned = re.sub(r"^[0-9]+(?:[.)]|\s)+", "", cleaned)
        cleaned = re.sub(r"[^a-z0-9_ ]+", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned.replace(" ", "_")

    @staticmethod
    def _extract_numeric_value(value_text: str) -> tuple[float | None, bool]:
        if not isinstance(value_text, str):
            return (None, False)

        match = re.search(r"[-+]?\d*\.?\d+(?:%|°)?", value_text.replace(",", " "))
        if not match:
            return (None, False)

        raw = match.group(0)
        has_percent = raw.endswith("%")
        has_degree = raw.endswith("°")
        try:
            numeric = float(raw.rstrip("%°"))
        except ValueError:
            return (None, False)

        if has_degree:
            return (numeric, False)

        return (numeric, has_percent)

    @staticmethod
    def _apply_percent_hint(operation: dict, percent_value: float) -> dict:
        op = operation.copy()
        action = op.get("action")

        # Percent adjustments are assumed to represent relative changes.
        if action in {"brightness", "contrast", "color", "sharpness"} and "factor" in op:
            op["factor"] = 1.0 + (percent_value / 100.0)
        elif action == "blur" and "radius" in op:
            # Interpret percentage as a relative blur amount and clamp to image-safe limits.
            op["radius"] = max(0.0, min(15.0, abs(percent_value)))
        elif action == "rotate" and "degrees" in op:
            op["degrees"] = percent_value

        return op

    @staticmethod
    def _serialize_response(response) -> dict | str | None:
        if response is None:
            return None

        # Prefer the SDK's conversion if available.
        to_dict = getattr(response, "to_dict", None)
        if callable(to_dict):
            try:
                return to_dict()
            except Exception:
                pass

        raw_result = getattr(response, "_result", None)
        if raw_result is not None:
            try:
                return raw_result.to_dict()
            except Exception:
                try:
                    return raw_result.__dict__
                except Exception:
                    return repr(raw_result)

        return repr(response)

    @staticmethod
    def _normalize_factor(
        value: float | int,
        *,
        min_value: float = 0.2,
        max_value: float = 4.0,
        threshold: float = 0.07,
    ) -> float | None:
        factor = GeneratorState._clamp_float(value, min_value, max_value)

        # Skip adjustments that are effectively no-ops.
        if abs(factor - 1.0) < threshold:
            return None

        # Amplify subtle changes to make edits more noticeable.
        if factor > 1.0:
            factor = min(max_value, 1.0 + (factor - 1.0) * 1.5)
        else:
            factor = max(min_value, 1.0 - (1.0 - factor) * 1.5)

        return factor

    def download_image(self):
        self.is_downloading = True
        yield
        image_url = self.edited_image if self.edited_image != DEFAULT_IMAGE else self.original_image
        filename = f"photo_edit_{datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.png"

        try:
            if image_url.startswith(UPLOAD_URL_PREFIX):
                local_name = image_url[len(UPLOAD_URL_PREFIX) :].split("?")[0]
                file_path = rx.get_upload_dir() / local_name
                if file_path.exists():
                    return rx.download(data=file_path.read_bytes(), filename=filename)

            if image_url.startswith("http"):
                response = requests.get(image_url)
                response.raise_for_status()
                image_data = response.content
                return rx.download(data=image_data, filename=filename)
            else:
                return rx.download(url=image_url, filename=filename)
        except Exception as e:
            yield rx.toast.error(f"Error downloading image: {e}")
        finally:
            self.is_downloading = False

    async def copy_image(self):
        try:
            image_url = self.edited_image if self.edited_image != DEFAULT_IMAGE else self.original_image
            if image_url == DEFAULT_IMAGE:
                image_url = self.router.page.full_raw_path + DEFAULT_IMAGE[1:]
            elif image_url.startswith("/"):
                base = self.router.page.full_raw_path.rstrip("/")
                image_url = f"{base}{image_url}"
            yield rx.set_clipboard(image_url)
        except Exception as e:
            yield rx.toast.error(f"Error copying image URL: {e}")

    def clear_images(self):
        self.original_image = ""
        self.edited_image = DEFAULT_IMAGE
        self.upload_files = []
        self.editing_prompt = ""


def copy_script():
    return rx.call_script(
        """
        refs['_client_state_setCopying'](true);
        setTimeout(() => {
            refs['_client_state_setCopying'](false);
        }, 1750);
        """
    )
