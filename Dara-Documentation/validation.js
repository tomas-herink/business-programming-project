document.addEventListener("DOMContentLoaded", () => {
  const description = document.querySelector("[data-character-count]");
  const counter = document.querySelector("[data-counter]");

  if (description && counter) {
    const updateCounter = () => {
      counter.textContent = `${description.value.length} / ${description.maxLength}`;
    };
    description.addEventListener("input", updateCounter);
    updateCounter();
  }

  document.querySelectorAll("form[data-validate]").forEach((form) => {
    const customerName = form.querySelector('input[name="customer_name"], input[name="name"]');
    const validateCustomerName = () => {
      if (!customerName) {
        return;
      }

      const value = customerName.value.trim();
      if (!value) {
        customerName.setCustomValidity("Customer name is required.");
      } else if (/\p{N}/u.test(value)) {
        customerName.setCustomValidity("Customer name cannot contain numbers.");
      } else {
        customerName.setCustomValidity("");
      }
    };

    customerName?.addEventListener("input", validateCustomerName);
    form.addEventListener("submit", (event) => {
      validateCustomerName();
      const email = form.querySelector('input[type="email"]');
      if (email && email.value.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim())) {
        email.setCustomValidity("Enter a valid email address.");
      } else if (email) {
        email.setCustomValidity("");
      }

      if (!form.checkValidity()) {
        event.preventDefault();
        form.reportValidity();
      }
    });
  });
});
