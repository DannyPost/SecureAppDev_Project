const commentBox = document.getElementById("body");
const preview = document.getElementById("comment-preview");

function updatePreview() {
    preview.textContent = commentBox.value;
}

if (commentBox && preview) {
    commentBox.addEventListener("input", updatePreview);
    updatePreview();
}