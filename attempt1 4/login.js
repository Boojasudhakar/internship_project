document.getElementById("togglePassword").addEventListener("click", () => {
  let pass = document.getElementById("password");
  pass.type = pass.type === "password" ? "text" : "password";
});

/* Login Loader + Auth Logic */
document.getElementById("loginForm").addEventListener("submit", (e) => {
  e.preventDefault();

  const username = document.getElementById("username").value.trim();
  const password = document.getElementById("password").value.trim();
  const error = document.getElementById("error");
  const loginBtn = document.getElementById("loginBtn");
  const loader = loginBtn.querySelector(".loader");
  const btnText = loginBtn.querySelector(".btn-text");

  loader.style.display = "inline-block";
  btnText.style.display = "none";

  setTimeout(() => {
    loader.style.display = "none";
    btnText.style.display = "inline-block";

    const savedUser = JSON.parse(localStorage.getItem("profile"));

    if (!savedUser) {
      error.textContent = "No account found. Please register first.";
      return;
    }

    if ((username === savedUser.email || username === savedUser.firstName) &&
        password === savedUser.password) {
      alert("✅ Login successful!");
      window.location.href = "dashboard.html";
    } else {
      error.textContent = "❌ Invalid username or password!";
    }

  }, 1200);
});
