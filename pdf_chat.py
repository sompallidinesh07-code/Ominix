import hashlib

from pypdf import PdfReader

from langchain_text_splitters import RecursiveCharacterTextSplitter

from langchain_community.vectorstores import FAISS

from langchain_huggingface import HuggingFaceEmbeddings


# ==========================
# PDF Text Extraction
# ==========================

def get_pdf_text(uploaded_pdf):

    uploaded_pdf.seek(0)

    reader = PdfReader(uploaded_pdf)

    text = ""

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:

            text += page_text + "\n"

    return text.strip()


# ==========================
# Create Text Chunks
# ==========================

def get_chunks(text):

    if not text or not text.strip():

        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.split_text(text)

    return [
        chunk
        for chunk in chunks
        if chunk.strip()
    ]


# ==========================
# Create Vector Store
# ==========================

def create_vector_store(chunks):

    if not chunks:

        return None

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    vector_store = FAISS.from_texts(
        chunks,
        embedding=embeddings
    )

    return vector_store


# ==========================
# Process PDF
# ==========================

def process_pdf(uploaded_pdf):

    uploaded_pdf.seek(0)

    pdf_bytes = uploaded_pdf.getvalue()

    pdf_id = hashlib.md5(
        pdf_bytes
    ).hexdigest()

    text = get_pdf_text(
        uploaded_pdf
    )

    if not text:

        return pdf_id, None

    chunks = get_chunks(
        text
    )

    if not chunks:

        return pdf_id, None

    vector_store = create_vector_store(
        chunks
    )

    return pdf_id, vector_store