/*Some aspects for the code adapted from: 
Lecture 7 - Secure Coding
Web Security with DVWA Lab
Lecture 6 - Validation of Input and Its Representation
Also Consulted MDN for understanding innerHTML property: https://developer.mozilla.org/en-US/docs/Web/API/Element/innerHTML

Lecture 7 uses location.hash; .substring(1); decodeURIComponent; document.write() and textContent*/

//selecting HTML elements
const commentBox = document.getElementById("body");
const preview = document.getElementById("comment-preview");

//update comment preview
function updatePreview() {
    preview.textContent = commentBox.value;
}

//listening for input
//check if both HTML elements exist before interacting with them
if (commentBox && preview) {
    commentBox.addEventListener("input", updatePreview);
    updatePreview();
}

//check if banner exists and if the URL has a fragment with content after #
const banner = document.getElementById("dom-banner");
if (banner && window.location.hash.length > 1) {
    banner.textContent = decodeURIComponent(window.location.hash.substring(1));
}