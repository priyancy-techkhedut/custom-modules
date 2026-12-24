
// Main-header

$(".main-head").fadeIn(1000);

$(function() {
                
    let currentSet = 1;          
    function customSlider() {
        if (currentSet === 1) {
        // Move to Set 2 (Images 3 & 4)
            $(".slider-track").animate({ left: "-100%" }, 2000);
            currentSet = 2;      
                        // Wait 4 seconds on images 3 & 4
            setTimeout(customSlider, 4000);
                        
        } else if (currentSet === 2) {
                        // Move to Set 3 (Images 5 & 6)
            $(".slider-track").animate({ left: "-200%" }, 2000);
            currentSet = 3;
                        
                        // Wait 4 seconds on images 5 & 6
            setTimeout(customSlider, 4000);
                        
        } else {
                        // Reset back to Set 1 (Images 1 & 2)
            $(".slider-track").animate({ left: "0%" }, 2000);
            currentSet = 1;
                        
                        // Wait 2 seconds on the home view
            setTimeout(customSlider, 4000);
        }
    }
                
                // Start the loop after 2 seconds
    setTimeout(customSlider, 4000);
                
                // Your profile text effect
    $(".profile-text").hide().fadeIn(1000); 
                
 });


$(document).ready(function() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                $("content-placeholder");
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