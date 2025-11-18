// main.js — Advanced animations for Story & Novel App

document.addEventListener("DOMContentLoaded", () => {
  console.log("✨ Story & Novel App loaded with aesthetic animations!");

  // ====== THEME TOGGLE ======
  const themeToggle = document.getElementById("themeToggle");
  const body = document.body;
  const THEME_KEY = "storyverse-theme";

  const updateToggleState = (isDark) => {
    if (themeToggle) {
      themeToggle.setAttribute("aria-checked", String(isDark));
    }
  };

  const applyTheme = (theme) => {
    if (theme === "dark") {
      body.classList.add("theme-dark");
      updateToggleState(true);
    } else {
      body.classList.remove("theme-dark");
      updateToggleState(false);
    }
  };

  const storedTheme = localStorage.getItem(THEME_KEY);
  if (storedTheme) {
    applyTheme(storedTheme);
  } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    applyTheme("dark");
  } else {
    applyTheme("light");
  }

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const isDark = body.classList.toggle("theme-dark");
      localStorage.setItem(THEME_KEY, isDark ? "dark" : "light");
      updateToggleState(isDark);
    });

    themeToggle.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        themeToggle.click();
      }
    });
  }

  // ====== SMOOTH SCROLL FOR INTERNAL LINKS ======
  document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener("click", function (e) {
      e.preventDefault();
      const target = document.querySelector(this.getAttribute("href"));
      if (target) {
        target.scrollIntoView({
          behavior: "smooth",
          block: "start"
        });
      }
    });
  });

  // ====== AUTO-HIDE FLASH MESSAGES WITH FADE OUT ======
  const alerts = document.querySelectorAll(".alert");
  alerts.forEach(alert => {
    setTimeout(() => {
      alert.style.transition = "all 0.5s ease";
      alert.style.opacity = "0";
      alert.style.transform = "translateY(-20px)";
      setTimeout(() => alert.remove(), 500);
    }, 3000);
  });

  // ====== ANIMATED CARDS ON SCROLL ======
  const observerOptions = {
    threshold: 0.1,
    rootMargin: "0px 0px -50px 0px"
  };

  const cardObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry, index) => {
      if (entry.isIntersecting) {
        setTimeout(() => {
          entry.target.style.opacity = "1";
          entry.target.style.transform = "translateY(0)";
        }, index * 100);
        cardObserver.unobserve(entry.target);
      }
    });
  }, observerOptions);

  const cards = document.querySelectorAll(".card, .story-card");
  cards.forEach(card => {
    card.style.opacity = "0";
    card.style.transform = "translateY(50px)";
    card.style.transition = "all 0.6s cubic-bezier(0.175, 0.885, 0.32, 1.275)";
    cardObserver.observe(card);
  });

  // ====== BUTTON RIPPLE EFFECT ======
  const buttons = document.querySelectorAll(".btn");
  buttons.forEach(button => {
    button.addEventListener("click", function(e) {
      const ripple = document.createElement("span");
      const rect = this.getBoundingClientRect();
      const size = Math.max(rect.width, rect.height);
      const x = e.clientX - rect.left - size / 2;
      const y = e.clientY - rect.top - size / 2;

      ripple.style.width = ripple.style.height = size + "px";
      ripple.style.left = x + "px";
      ripple.style.top = y + "px";
      ripple.style.position = "absolute";
      ripple.style.borderRadius = "50%";
      ripple.style.background = "rgba(255, 255, 255, 0.5)";
      ripple.style.transform = "scale(0)";
      ripple.style.animation = "ripple 0.6s ease-out";
      ripple.style.pointerEvents = "none";

      this.style.position = "relative";
      this.style.overflow = "hidden";
      this.appendChild(ripple);

      setTimeout(() => ripple.remove(), 600);
    });
  });

  // Add ripple animation keyframe
  if (!document.querySelector("#ripple-style")) {
    const style = document.createElement("style");
    style.id = "ripple-style";
    style.textContent = `
      @keyframes ripple {
        to {
          transform: scale(2);
          opacity: 0;
        }
      }
    `;
    document.head.appendChild(style);
  }

  // ====== PARALLAX EFFECT ON SCROLL ======
  let lastScroll = 0;
  window.addEventListener("scroll", () => {
    const currentScroll = window.pageYOffset;
    const scrollSpeed = Math.abs(currentScroll - lastScroll);
    
    // Subtle parallax for cards
    cards.forEach((card, index) => {
      const rect = card.getBoundingClientRect();
      const scrollPercent = (window.innerHeight - rect.top) / window.innerHeight;
      
      if (scrollPercent > 0 && scrollPercent < 1) {
        const offset = (scrollPercent - 0.5) * 20;
        card.style.transform = `translateY(${offset}px)`;
      }
    });

    lastScroll = currentScroll;
  });

  // ====== TYPING EFFECT FOR HEADERS ======
  const animateHeaders = () => {
    const headers = document.querySelectorAll("h2, h3");
    
    headers.forEach((header, idx) => {
      if (header.getAttribute("data-animated")) return;
      
      const text = header.textContent;
      header.textContent = "";
      header.setAttribute("data-animated", "true");
      
      let charIndex = 0;
      const typingInterval = setInterval(() => {
        if (charIndex < text.length) {
          header.textContent += text.charAt(charIndex);
          charIndex++;
        } else {
          clearInterval(typingInterval);
        }
      }, 50);
    });
  };

  // Trigger typing effect when headers come into view
  const headerObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting && !entry.target.getAttribute("data-animated")) {
        const text = entry.target.textContent;
        entry.target.textContent = "";
        entry.target.setAttribute("data-animated", "true");
        
        let charIndex = 0;
        const typingInterval = setInterval(() => {
          if (charIndex < text.length) {
            entry.target.textContent += text.charAt(charIndex);
            charIndex++;
          } else {
            clearInterval(typingInterval);
          }
        }, 30);
        
        headerObserver.unobserve(entry.target);
      }
    });
  }, { threshold: 0.5 });

  document.querySelectorAll("h2:not([data-animated])").forEach(h => {
    if (h.getBoundingClientRect().top > window.innerHeight) {
      headerObserver.observe(h);
    }
  });

  // ====== HOVER GLOW FOR IMAGES ======
  const images = document.querySelectorAll("img");
  images.forEach(img => {
    img.addEventListener("mouseenter", function() {
      this.style.filter = "brightness(1.2) drop-shadow(0 0 20px rgba(138, 43, 226, 0.6))";
    });
    
    img.addEventListener("mouseleave", function() {
      this.style.filter = "";
    });
  });

  // ====== ANIMATED NAVBAR ON SCROLL ======
  const navbar = document.querySelector(".navbar");
  let lastScrollTop = 0;
  
  window.addEventListener("scroll", () => {
    const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
    
    if (scrollTop > 100) {
      navbar.style.padding = "0.5rem 0";
      navbar.style.boxShadow = "0 10px 40px rgba(138, 43, 226, 0.4)";
    } else {
      navbar.style.padding = "1rem 0";
      navbar.style.boxShadow = "0 5px 30px rgba(138, 43, 226, 0.2)";
    }
    
    lastScrollTop = scrollTop;
  });

  // ====== DYNAMIC PARTICLE SYSTEM ======
  const createParticles = () => {
    const particleCount = 30;
    const particleContainer = document.createElement("div");
    particleContainer.style.position = "fixed";
    particleContainer.style.top = "0";
    particleContainer.style.left = "0";
    particleContainer.style.width = "100%";
    particleContainer.style.height = "100%";
    particleContainer.style.pointerEvents = "none";
    particleContainer.style.zIndex = "0";
    particleContainer.style.overflow = "hidden";
    document.body.appendChild(particleContainer);

    for (let i = 0; i < particleCount; i++) {
      const particle = document.createElement("div");
      const size = Math.random() * 4 + 2;
      const duration = Math.random() * 20 + 10;
      const delay = Math.random() * 5;
      const startX = Math.random() * 100;
      
      particle.style.position = "absolute";
      particle.style.width = size + "px";
      particle.style.height = size + "px";
      particle.style.borderRadius = "50%";
      particle.style.background = `rgba(${Math.random() * 100 + 155}, ${Math.random() * 100 + 100}, 255, ${Math.random() * 0.3 + 0.2})`;
      particle.style.left = startX + "%";
      particle.style.top = "100%";
      particle.style.animation = `floatUp ${duration}s linear ${delay}s infinite`;
      particle.style.boxShadow = "0 0 10px rgba(138, 43, 226, 0.5)";
      
      particleContainer.appendChild(particle);
    }
  };

  // Add float animation
  if (!document.querySelector("#float-style")) {
    const style = document.createElement("style");
    style.id = "float-style";
    style.textContent = `
      @keyframes floatUp {
        0% {
          transform: translateY(0) translateX(0) rotate(0deg);
          opacity: 0;
        }
        10% {
          opacity: 1;
        }
        90% {
          opacity: 1;
        }
        100% {
          transform: translateY(-100vh) translateX(${Math.random() * 100 - 50}px) rotate(360deg);
          opacity: 0;
        }
      }
    `;
    document.head.appendChild(style);
  }

  createParticles();

  // ====== FORM INPUT ANIMATIONS ======
  const formInputs = document.querySelectorAll(".form-control, .form-select");
  formInputs.forEach(input => {
    input.addEventListener("focus", function() {
      this.style.transform = "scale(1.02)";
      this.parentElement.style.transform = "translateY(-2px)";
    });
    
    input.addEventListener("blur", function() {
      this.style.transform = "scale(1)";
      this.parentElement.style.transform = "translateY(0)";
    });
  });

  // ====== MOUSE TRAIL EFFECT ======
  const createMouseTrail = () => {
    let trails = [];
    const maxTrails = 20;

    document.addEventListener("mousemove", (e) => {
      const trail = document.createElement("div");
      trail.style.position = "fixed";
      trail.style.width = "8px";
      trail.style.height = "8px";
      trail.style.borderRadius = "50%";
      trail.style.background = "radial-gradient(circle, rgba(138, 43, 226, 0.6), transparent)";
      trail.style.left = e.clientX + "px";
      trail.style.top = e.clientY + "px";
      trail.style.pointerEvents = "none";
      trail.style.zIndex = "9999";
      trail.style.transform = "translate(-50%, -50%)";
      trail.style.transition = "all 0.5s ease-out";
      
      document.body.appendChild(trail);
      trails.push(trail);

      setTimeout(() => {
        trail.style.opacity = "0";
        trail.style.transform = "translate(-50%, -50%) scale(2)";
      }, 10);

      setTimeout(() => {
        trail.remove();
        trails.shift();
      }, 500);

      if (trails.length > maxTrails) {
        trails[0].remove();
        trails.shift();
      }
    });
  };

  createMouseTrail();

  // ====== PAGE LOAD ANIMATION ======
  document.body.style.opacity = "0";
  setTimeout(() => {
    document.body.style.transition = "opacity 1s ease";
    document.body.style.opacity = "1";
  }, 100);

  // ====== CAROUSEL ENHANCEMENTS ======
  const carousel = document.querySelector("#featuredCarousel");
  if (carousel) {
    // Pause carousel on hover
    carousel.addEventListener("mouseenter", () => {
      const bsCarousel = bootstrap.Carousel.getInstance(carousel);
      if (bsCarousel) {
        bsCarousel.pause();
      }
    });
    
    carousel.addEventListener("mouseleave", () => {
      const bsCarousel = bootstrap.Carousel.getInstance(carousel);
      if (bsCarousel) {
        bsCarousel.cycle();
      }
    });

    // Add fade transition effect
    carousel.addEventListener("slide.bs.carousel", () => {
      const activeItem = carousel.querySelector(".carousel-item.active");
      if (activeItem) {
        activeItem.style.transition = "opacity 0.6s ease-in-out";
      }
    });
  }

  // ====== CATEGORY TABS SMOOTH SCROLL ======
  const categoryTabs = document.querySelectorAll(".category-tabs .nav-link");
  categoryTabs.forEach(tab => {
    tab.addEventListener("click", (e) => {
      // Smooth scroll to top when switching categories
      window.scrollTo({
        top: 0,
        behavior: "smooth"
      });
    });
  });

  console.log("🌟 All animations initialized successfully!");

  const shareButtons = document.querySelectorAll(".btn-share");
  shareButtons.forEach(button => {
    const originalLabel = button.innerHTML;

    button.addEventListener("click", async () => {
      const shareTitle = button.dataset.shareTitle || document.title;
      const shareUrl = button.dataset.shareUrl || window.location.href;

      try {
        if (navigator.share) {
          await navigator.share({ title: shareTitle, url: shareUrl });
          button.innerHTML = "✅ Shared";
        } else if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(shareUrl);
          button.innerHTML = "✅ Link Copied";
        } else {
          const input = document.createElement("input");
          input.value = shareUrl;
          document.body.appendChild(input);
          input.select();
          document.execCommand("copy");
          document.body.removeChild(input);
          button.innerHTML = "✅ Link Copied";
        }
      } catch (error) {
        console.warn("Share/copy action interrupted:", error);
        button.innerHTML = "⚠️ Try Again";
      }

      button.classList.add("btn-like-active");
      setTimeout(() => {
        button.innerHTML = originalLabel;
        button.classList.remove("btn-like-active");
      }, 2000);
    });
  });
});