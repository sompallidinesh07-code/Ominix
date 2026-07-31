import google.generativeai as genai
from PIL import Image

def process_image(uploaded_image, image_prompt):

    image = Image.open(uploaded_image)

    model = genai.GenerativeModel("gemini-2.5-flash")

    try:
        response = model.generate_content(
            [image_prompt, image]
        )

        return response.text

    except Exception as e:

        print("Vision Error:", e)

        return (
            "❌ Image analysis is currently unavailable.\n\n"
            "Gemini Vision quota has been exceeded. "
            "Please try again later or use another Gemini API key."
        )