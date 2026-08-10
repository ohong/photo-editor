# AI Photo Editor

A powerful photo editing application built with [Reflex](https://reflex.dev/) that uses natural language commands powered by Google Gemini AI to transform your images.

## Features

- 🖼️ **Easy Image Upload** - Drag and drop or select images to edit
- 🤖 **Natural Language Editing** - Use simple commands like "Remove the people in the background" or "Make the image brighter"
- 🔄 **Before/After Comparison** - Side-by-side slider to compare original vs edited images
- 📱 **Responsive Design** - Works seamlessly on desktop and mobile devices
- ⚡ **Real-time Processing** - Fast image editing powered by Google Gemini AI

## Setup

### 1. Get Your Google Gemini API Key

1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Create a new API key
3. Copy the API key for the next step

### 2. Configure Environment Variables

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```

2. Edit the `.env` file and add your Gemini API key:
   ```bash
   # Replace 'your_gemini_api_key_here' with your actual API key
   GEMINI_API_KEY=your_actual_api_key_here
   ```

### 3. Install Dependencies

Make sure you have Python 3.11+ installed, then install the required dependencies:

```bash
# Using uv (recommended)
uv sync

# Or using pip
pip install -r pyproject.toml
```

### 4. Run the Application

Start the Reflex development server:

```bash
reflex run
```

The application will be available at:
- **Frontend**: http://localhost:3000
- **Backend**: http://localhost:8000

## How to Use

1. **Upload an Image**: Click "Select Image" or drag and drop a photo into the upload area
2. **Enter Editing Instructions**: Type natural language commands in the text area, such as:
   - "Remove the people in the background"
   - "Make the image brighter and more vibrant"
   - "Add more contrast to the photo"
   - "Apply a blur effect to the background"
   - "Sharpen the details in the image"
3. **Edit**: Click the "Edit Image" button to process your request
4. **Compare**: Use the before/after slider to see the changes
5. **Download**: Save your edited image using the download button

## Example Editing Commands

- **Object Removal**: "Remove the cars from the street"
- **Color Adjustments**: "Make the colors more saturated"
- **Lighting**: "Brighten the shadows" or "Reduce the highlights"
- **Effects**: "Add a vintage filter" or "Make it look more dramatic"
- **Background**: "Blur the background" or "Change the background to a sunset"

## Project Structure

```
photo-editor/
├── photo_editor/
│   ├── __init__.py
│   └── photo_editor.py       # Main Reflex application
├── backend/
│   ├── __init__.py
│   └── generation.py         # Photo editing logic with Gemini AI
├── components/
│   ├── __init__.py
│   ├── options_ui.py         # UI components for photo editing
│   └── react_zoom.py         # Image zoom functionality
├── pages/
│   ├── __init__.py
│   └── index.py              # Main page with upload/edit interface
├── views/
│   ├── __init__.py
│   ├── sidebar.py            # Sidebar with editing tips
│   └── mobile_ui.py          # Mobile responsive layout
├── assets/                   # Static assets (images, icons, CSS)
├── styles.py                 # Application styling
├── .env.example              # Environment variables template
└── rxconfig.py               # Reflex configuration
```

## Technologies Used

- **[Reflex](https://reflex.dev/)** - Full-stack Python framework for web apps
- **[Google Gemini AI](https://ai.google.dev/)** - Advanced AI for understanding image editing requests
- **[Pillow (PIL)](https://pillow.readthedocs.io/)** - Python image processing library
- **[React Image Zoom](https://www.npmjs.com/package/react-medium-image-zoom)** - Interactive image zoom component


## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

If you encounter any issues or have questions:
1. Check the [Reflex Documentation](https://reflex.dev/docs/)
2. Visit [Google AI Studio Help](https://ai.google.dev/docs)
3. Open an issue in this repository
