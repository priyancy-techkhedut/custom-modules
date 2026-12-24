
const counters = document.querySelectorAll('.counter');

const runCounter = (el) => {
    const target = +el.getAttribute('data-target'); // Get target number
    let count = 0;
    const speed = 40; // Higher is slower

    const updateCount = () => {
        const increment = Math.ceil(target / 20); // Smooth stepping
        if (count < target) {
            count += increment;
            el.innerText = count > target ? target : count; // Prevent overshoot
            setTimeout(updateCount, speed);
        } else {
            el.innerText = target + "+";
        }
    };
    updateCount();
};

// Intersection Observer: Only start when section is on screen
const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            runCounter(entry.target);
            observer.unobserve(entry.target); // Stop observing once started
        }
    });
}, { threshold: 0.5 }); // Starts when 50% of the card is visible

counters.forEach(counter => observer.observe(counter));




$(document).ready(function() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                $(entry.target).addClass('is-visible');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.2 });

    // Watch everything with the base class
    $(".scroll-reveal").each(function() {
        observer.observe(this);
    });
});


