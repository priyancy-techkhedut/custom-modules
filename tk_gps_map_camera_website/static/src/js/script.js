(function () {
    "use strict";
    document.addEventListener("DOMContentLoaded", function () {
        // nav shadow on scroll
        const nav = document.getElementById('nav');
        if (nav) {
            window.addEventListener('scroll', () => {
                nav.classList.toggle('scrolled', window.scrollY > 12);
            });
        }

        // scroll reveal
        const io = new IntersectionObserver((es) => {
            es.forEach(e => {
                if (e.isIntersecting) {
                    e.target.classList.add('in');
                    io.unobserve(e.target);
                }
            });
        }, { threshold: .12 });

        document.querySelectorAll('.reveal').forEach((el, i) => {
            el.style.transitionDelay = (Math.min(i % 4, 3) * 60) + 'ms';
            io.observe(el);
        });

        // live ticking timestamp in hero stamp + overlay
        const pad = n => String(n).padStart(2, '0');
        function tick() {
            const d = new Date();
            const t = pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
            document.querySelectorAll('[data-clock]').forEach(el => el.textContent = t);
        }
        setInterval(tick, 1000);
        tick();

        // template category toggle (visual only)
        document.querySelectorAll('.tpl-cat').forEach(c => c.addEventListener('click', () => {
            document.querySelectorAll('.tpl-cat').forEach(x => x.classList.remove('on'));
            c.classList.add('on');
        }));
    });
})();
