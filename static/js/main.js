// Online Lottery System (OLS) - number picker used on the booking and publish-result pages.
document.addEventListener("DOMContentLoaded", function () {
  const picker = document.getElementById("number-picker");
  if (!picker) return;

  const max = parseInt(picker.dataset.max, 10);
  const count = parseInt(picker.dataset.count, 10);
  const grid = document.getElementById("number-grid");
  const input = document.getElementById("numbers-input");
  const display = document.getElementById("selected-display");
  const counter = document.getElementById("counter");
  const submitBtn = document.getElementById("submit-btn");
  const selected = new Set();
  const buttons = {};

  function render() {
    const list = Array.from(selected).sort((a, b) => a - b);
    input.value = list.join(",");
    counter.textContent = list.length;
    display.innerHTML = "";
    list.forEach(function (n) {
      const span = document.createElement("span");
      span.className = "ball";
      span.textContent = n;
      display.appendChild(span);
    });
    for (let n = 1; n <= max; n++) buttons[n].classList.toggle("selected", selected.has(n));
    submitBtn.disabled = list.length !== count;
  }

  for (let n = 1; n <= max; n++) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "num-btn";
    b.textContent = n;
    b.addEventListener("click", function () {
      if (selected.has(n)) selected.delete(n);
      else if (selected.size < count) selected.add(n);
      render();
    });
    buttons[n] = b;
    grid.appendChild(b);
  }

  // Restore numbers after a failed form submission.
  input.value.split(",").forEach(function (v) {
    const n = parseInt(v, 10);
    if (n >= 1 && n <= max && selected.size < count) selected.add(n);
  });

  document.getElementById("clear-btn").addEventListener("click", function () {
    selected.clear();
    render();
  });

  document.getElementById("quick-pick-btn").addEventListener("click", function () {
    fetch(picker.dataset.quickpickUrl, { headers: { Accept: "application/json" } })
      .then(function (r) { return r.json(); })
      .then(function (data) {
        selected.clear();
        data.numbers.forEach(function (n) { selected.add(n); });
        render();
      })
      .catch(function () { alert("Could not generate numbers. Please try again."); });
  });

  render();
});
