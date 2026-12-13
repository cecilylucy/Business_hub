document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-confirm]").forEach((el) => {
    const eventName = el.tagName === "FORM" ? "submit" : "click";
    el.addEventListener(eventName, (event) => {
      if (!window.confirm(el.dataset.confirm)) event.preventDefault();
    });
  });

  document.querySelectorAll(".invalid-feedback").forEach((feedback) => {
    const field = feedback.closest(".mb-3");
    if (field) field.querySelectorAll("input, select, textarea").forEach((el) => el.classList.add("is-invalid"));
  });

  document.querySelectorAll(".alert-success, .alert-info").forEach((alert) => {
    setTimeout(() => {
      if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(alert).close();
    }, 6000);
  });

  document.querySelectorAll("[data-copy], [data-copy-target]").forEach((button) => {
    button.addEventListener("click", async () => {
      let text = button.dataset.copy;
      if (button.dataset.copyTarget) {
        const target = document.querySelector(button.dataset.copyTarget);
        text = target ? target.value || target.textContent.trim() : "";
      }
      const original = button.innerHTML;
      try {
        await navigator.clipboard.writeText(text);
      } catch (error) {
        const area = document.createElement("textarea");
        area.value = text;
        document.body.appendChild(area);
        area.select();
        document.execCommand("copy");
        area.remove();
      }
      button.innerHTML = '<i class="bi bi-check2"></i> Copied';
      setTimeout(() => (button.innerHTML = original), 1500);
    });
  });

  document.querySelectorAll("[data-counter]").forEach((input) => {
    const limit = parseInt(input.dataset.counter, 10);
    const counter = document.createElement("div");
    counter.className = "counter";
    input.insertAdjacentElement("afterend", counter);
    const update = () => {
      counter.textContent = `${input.value.length} / ${limit}`;
      counter.classList.toggle("over", input.value.length > limit);
    };
    input.addEventListener("input", update);
    update();
  });

  const payForm = document.getElementById("pay-form");
  if (payForm) initStkForm(payForm);
});

function initStkForm(form) {
  const feedback = document.getElementById("pay-feedback");
  const submit = document.getElementById("pay-submit");
  let timer = null;

  const show = (message, level) => {
    feedback.className = `alert alert-${level} mt-3`;
    feedback.textContent = message;
  };

  const poll = (statusUrl, attempts) => {
    if (attempts <= 0) {
      show("Still waiting. If you paid, refresh this page in a minute, or use Mark as paid.", "warning");
      submit.disabled = false;
      return;
    }
    timer = setTimeout(async () => {
      try {
        const response = await fetch(statusUrl, { headers: { "X-Requested-With": "XMLHttpRequest" } });
        const data = await response.json();
        if (data.status === "success") {
          show(`Payment received. Receipt ${data.receipt}.`, "success");
          setTimeout(() => window.location.reload(), 1500);
          return;
        }
        if (data.status === "failed" || data.status === "cancelled") {
          show(data.message || "The payment was not completed.", "danger");
          submit.disabled = false;
          return;
        }
      } catch (error) {
        /* keep polling */
      }
      poll(statusUrl, attempts - 1);
    }, 3000);
  };

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearTimeout(timer);
    submit.disabled = true;
    show("Sending the payment request...", "info");
    try {
      const response = await fetch(form.dataset.url, {
        method: "POST",
        body: new FormData(form),
        headers: {
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRFToken": form.querySelector("[name=csrfmiddlewaretoken]").value,
        },
      });
      const data = await response.json();
      if (!data.ok) {
        show(data.message, "danger");
        submit.disabled = false;
        return;
      }
      show(data.message, "info");
      poll(data.status_url, 40);
    } catch (error) {
      show("Network error. Please try again.", "danger");
      submit.disabled = false;
    }
  });
}
