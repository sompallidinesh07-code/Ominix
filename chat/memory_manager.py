from storage.database import (
    save_memory as sb_save_memory,
    load_memory as sb_load_memory,
    clear_memory as sb_clear_memory,
    delete_memory_key as sb_delete_memory_key,
)


def save_memory(key, value):
    """
    Save or update a memory.
    """
    return sb_save_memory(key, value)


def get_memory():
    """
    Return all saved memories.
    """
    return sb_load_memory()


def clear_memory():
    """
    Delete all entries from the user_memory table.
    """
    return sb_clear_memory()


def delete_memory_key(key):
    """
    Delete a single memory entry by key.
    """
    return sb_delete_memory_key(key)
