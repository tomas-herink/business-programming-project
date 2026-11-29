// Count the characters in the description box and show the number below it.
var descriptionBox = document.getElementById("description");
var counter = document.getElementById("char-count");

function updateCharacterCount() {
    var count = descriptionBox.value.length;
    counter.textContent = count + " characters";
}

// The counter is only needed on the create and edit pages.
if (descriptionBox && counter) {
    descriptionBox.addEventListener("input", updateCharacterCount);
    updateCharacterCount();
}
