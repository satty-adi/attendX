// Smooth Scroll for Navigation
document.querySelectorAll('.nav-links a').forEach(link => {
    link.addEventListener('click', e => {
      e.preventDefault();
      const targetId = link.getAttribute('href').substring(1);
      const targetSection = document.getElementById(targetId);
      if (targetSection) {
        window.scrollTo({
          top: targetSection.offsetTop - 60,
          behavior: 'smooth'
        });
      }
    });
  });
  
  // Login Form Handling (only if form exists)
  const loginForm = document.querySelector('.login-form');
  if (loginForm) {
    loginForm.addEventListener('submit', e => {
      e.preventDefault();
      
      const email = document.getElementById('email')?.value.trim();
      const password = document.getElementById('password')?.value.trim();
      
      if (!email || !password) {
        alert('⚠️ Please enter both email and password.');
        return;
      }
  
      if (email === "admin@example.com" && password === "admin123") {
        alert("✅ Login successful! Redirecting to dashboard...");
        // later: window.location.href = "/dashboard.html";
      } else {
        alert("❌ Invalid email or password. Try again.");
      }
    });
  }
  
  // Feature Card Hover Effect
  const cards = document.querySelectorAll('.card');
  cards.forEach(card => {
    card.addEventListener('mouseenter', () => {
      card.style.transform = "translateY(-10px) scale(1.05)";
      card.style.boxShadow = "0 8px 20px rgba(0, 0, 0, 0.6)";
    });
    card.addEventListener('mouseleave', () => {
      card.style.transform = "translateY(0) scale(1)";
      card.style.boxShadow = "none";
    });
  });
  
  // Theme Toggle Button
  const themeToggle = document.createElement("button");
  themeToggle.innerText = "🌓 Toggle Theme";
  themeToggle.classList.add("btn");
  themeToggle.style.position = "fixed";
  themeToggle.style.bottom = "20px";
  themeToggle.style.right = "20px";
  themeToggle.style.zIndex = "9999";
  document.body.appendChild(themeToggle);
  
  themeToggle.addEventListener("click", () => {
    document.body.classList.toggle("light-theme");
  });