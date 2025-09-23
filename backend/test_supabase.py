from supabase_client import insert_quote, upload_image

# Test insertion
res = insert_quote(
    author="Albert Einstein",
    text="Life is like riding a bicycle. To keep your balance you must keep moving.",
    link="https://www.brainyquote.com/quotes/albert_einstein_133991",
    image_url=None
)
print("✅ Insertion résultat :", res)

# (optionnel) Test upload image
res_url = upload_image("test.jpg", "test.jpg")
print("✅ Image URL :", res_url)
