const commentBox = document.getElementById("body");
const preview = document.getElementById("comment-preview");

function updatePreview() {
    preview.innerHTML = commentBox.value;
}

if (commentBox && preview) {
    commentBox.addEventListener("input", updatePreview);
    updatePreview();
}

const banner = document.getElementById("dom-banner");
if (banner && window.location.hash.length > 1) {
    banner.innerHTML = decodeURIComponent(window.location.hash.substring(1));
}