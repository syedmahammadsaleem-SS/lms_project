/**
 * EduFlow LMS - Main JavaScript
 * ================================
 * Handles: animations, quiz timer, progress, notifications
 */

// ─── Auto-dismiss Flash Messages ──────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {

  // Auto-close flash alerts after 5 seconds
  const alerts = document.querySelectorAll('.flash-container .alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    }, 5000);
  });

  // Initialize all tooltips
  const tooltipEls = document.querySelectorAll('[data-bs-toggle="tooltip"]');
  tooltipEls.forEach(el => new bootstrap.Tooltip(el));

  // Active nav link highlight
  highlightActiveNav();

  // Animate numbers in stat cards
  animateNumbers();

});


// ─── Active Nav Link ──────────────────────────────────────────────────────────
function highlightActiveNav() {
  const currentPath = window.location.pathname;
  document.querySelectorAll('.navbar-nav .nav-link').forEach(link => {
    if (link.getAttribute('href') === currentPath) {
      link.classList.add('active');
    }
  });
}


// ─── Animate Stat Numbers ─────────────────────────────────────────────────────
function animateNumbers() {
  const statNumbers = document.querySelectorAll('.stat-number[data-target]');
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const target = parseInt(entry.target.getAttribute('data-target'));
        countUp(entry.target, target);
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.5 });

  statNumbers.forEach(el => observer.observe(el));
}

function countUp(element, target) {
  let current = 0;
  const step = Math.max(1, Math.floor(target / 50));
  const timer = setInterval(() => {
    current = Math.min(current + step, target);
    element.textContent = current.toLocaleString();
    if (current >= target) clearInterval(timer);
  }, 30);
}


// ─── Quiz Timer ───────────────────────────────────────────────────────────────
// Called from quiz page: startQuizTimer(timeLimitInMinutes)
function startQuizTimer(minutes) {
  let seconds = minutes * 60;
  const display = document.getElementById('quiz-timer');
  if (!display) return;

  const interval = setInterval(() => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    display.textContent = `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;

    // Turn red in last 5 minutes
    if (seconds <= 300) {
      display.classList.add('text-danger');
      display.classList.remove('text-success');
    }

    if (seconds <= 0) {
      clearInterval(interval);
      display.textContent = "Time's Up!";
      // Auto-submit the quiz form
      const form = document.getElementById('quiz-form');
      if (form) form.submit();
    }

    seconds--;
  }, 1000);
}


// ─── Quiz Option Selection ────────────────────────────────────────────────────
function selectOption(questionId, option, element) {
  // Deselect all options for this question
  document.querySelectorAll(`.quiz-option[data-q="${questionId}"]`).forEach(el => {
    el.classList.remove('selected');
  });

  // Select the clicked option
  element.classList.add('selected');

  // Update hidden input value
  const input = document.getElementById(`ans_${questionId}`);
  if (input) input.value = option;
}


// ─── Mark Lesson Complete ─────────────────────────────────────────────────────
function markLessonComplete(lessonId) {
  const btn = document.getElementById('complete-btn');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving...';
  }

  fetch(`/student/lesson/${lessonId}/complete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      // Update progress bar
      const bar = document.getElementById('progress-bar');
      const label = document.getElementById('progress-label');
      if (bar) bar.style.width = data.progress + '%';
      if (label) label.textContent = data.progress + '% Complete';

      if (btn) {
        btn.innerHTML = '✅ Completed!';
        btn.classList.remove('btn-primary');
        btn.classList.add('btn-success');
      }

      if (data.is_course_completed) {
        showCongrats();
      }
    }
  })
  .catch(err => {
    console.error(err);
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = 'Mark as Complete';
    }
  });
}


// ─── Show Congratulations Modal ───────────────────────────────────────────────
function showCongrats() {
  const modal = new bootstrap.Modal(document.getElementById('congratsModal'));
  if (modal) modal.show();
}


// ─── File Upload Preview ──────────────────────────────────────────────────────
function previewImage(input, previewId) {
  const preview = document.getElementById(previewId);
  if (!preview) return;

  if (input.files && input.files[0]) {
    const reader = new FileReader();
    reader.onload = function(e) {
      preview.src = e.target.result;
      preview.style.display = 'block';
    };
    reader.readAsDataURL(input.files[0]);
  }
}


// ─── Search with Debounce ─────────────────────────────────────────────────────
function debounce(fn, delay) {
  let timer;
  return function (...args) {
    clearTimeout(timer);
    timer = setTimeout(() => fn.apply(this, args), delay);
  };
}


// ─── Confirm Delete ───────────────────────────────────────────────────────────
function confirmDelete(formId, itemName) {
  if (confirm(`Are you sure you want to delete "${itemName}"? This cannot be undone.`)) {
    document.getElementById(formId).submit();
  }
}


// ─── Star Rating UI ───────────────────────────────────────────────────────────
function setupStarRating() {
  const stars = document.querySelectorAll('.star-input');
  stars.forEach(star => {
    star.addEventListener('mouseover', function() {
      const value = this.getAttribute('data-value');
      stars.forEach(s => {
        s.classList.toggle('active', s.getAttribute('data-value') <= value);
      });
    });

    star.addEventListener('click', function() {
      const value = this.getAttribute('data-value');
      document.getElementById('rating-value').value = value;
      stars.forEach(s => {
        s.classList.toggle('selected', s.getAttribute('data-value') <= value);
      });
    });
  });
}

document.addEventListener('DOMContentLoaded', setupStarRating);


// ─── Smooth scroll for anchor links ───────────────────────────────────────────
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
  anchor.addEventListener('click', function (e) {
    const target = document.querySelector(this.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  });
});
