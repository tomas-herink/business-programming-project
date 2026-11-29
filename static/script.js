// Customer Support Ticket Web App - browser-side interactions
// 1. Character counter for the description box
// 2. Form validation before the form is sent to the server

document.addEventListener("DOMContentLoaded", function () {
    var form = document.getElementById("ticket-form");
    if (!form) {
        return; // this page has no ticket form
    }

    var description = document.getElementById("description");
    var counter = document.getElementById("description-counter");
    var maxLength = parseInt(description.getAttribute("maxlength"), 10);

    // ---- 1. Character counter -------------------------------------------
    function updateCounter() {
        var used = description.value.length;
        counter.textContent = used + " / " + maxLength + " characters";
        // Turn the counter orange when the user is close to the limit.
        counter.classList.toggle("counter-warning", used > maxLength * 0.9);
    }

    description.addEventListener("input", updateCounter);
    updateCounter(); // show the right number when editing an existing ticket

    // ---- 2. Form validation ---------------------------------------------
    var emailPattern = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

    function showError(fieldId, message) {
        var input = document.getElementById(fieldId);
        var errorBox = document.getElementById(fieldId + "-error");
        errorBox.textContent = message;
        input.classList.toggle("input-error", message !== "");
    }

    function validateForm() {
        var isValid = true;
        var fields = ["name", "email", "subject", "description"];

        fields.forEach(function (fieldId) {
            var value = document.getElementById(fieldId).value.trim();
            var label = fieldId.charAt(0).toUpperCase() + fieldId.slice(1);
            if (value === "") {
                showError(fieldId, label + " is required.");
                isValid = false;
            } else {
                showError(fieldId, "");
            }
        });

        var email = document.getElementById("email").value.trim();
        if (email !== "" && !emailPattern.test(email)) {
            showError("email", "Please enter a valid email address, e.g. name@example.com.");
            isValid = false;
        }
        return isValid;
    }

    form.addEventListener("submit", function (event) {
        if (!validateForm()) {
            event.preventDefault(); // stop the form from being sent
            var firstError = form.querySelector(".input-error");
            if (firstError) {
                firstError.focus();
            }
        }
    });
});
