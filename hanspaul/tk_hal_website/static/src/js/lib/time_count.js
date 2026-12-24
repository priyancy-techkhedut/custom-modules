/* __define_shadowed__ */
(function(){
var define; // local shadow, see comment at top of this file
// time countdown 1
var daysEl = document.getElementById("days");
var hoursEl = document.getElementById("hours");
var minutesEl = document.getElementById("minutes");

if (daysEl && hoursEl && minutesEl) {
    var countDownDate1 = new Date("Jan 6, 2024 15:37:25").getTime();

    var x1 = setInterval(function () {
        var now = new Date().getTime();
        var distance = countDownDate1 - now;

        var days = Math.floor(distance / (1000 * 60 * 60 * 24));
        var hours = Math.floor(
            (distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60)
        );
        var minutes = Math.floor(
            (distance % (1000 * 60 * 60)) / (1000 * 60)
        );

        if (distance < 0) {
            clearInterval(x1);

            daysEl.innerHTML = "00";
            hoursEl.innerHTML = "00";
            minutesEl.innerHTML = "00";
        } else {
            daysEl.innerHTML = days;
            hoursEl.innerHTML = hours;
            minutesEl.innerHTML = minutes;
        }
    }, 1000);
}


// time countdown 2
var dayEl = document.getElementById("day");
var hourEl = document.getElementById("hour");
var minuteEl = document.getElementById("minute");
var secondEl = document.getElementById("second");

if (dayEl && hourEl && minuteEl && secondEl) {
    var countDownDate2 = new Date("Jan 4, 2024 15:37:25").getTime();

    var x2 = setInterval(function () {
        var now = new Date().getTime();
        var distance = countDownDate2 - now;

        var day = Math.floor(distance / (1000 * 60 * 60 * 24));
        var hour = Math.floor(
            (distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60)
        );
        var minute = Math.floor(
            (distance % (1000 * 60 * 60)) / (1000 * 60)
        );
        var second = Math.floor(
            (distance % (1000 * 60)) / 1000
        );

        if (distance < 0) {
            clearInterval(x2);

            dayEl.innerHTML = "00";
            hourEl.innerHTML = "00";
            minuteEl.innerHTML = "00";
            secondEl.innerHTML = "00";
        } else {
            dayEl.innerHTML = day + ":";
            hourEl.innerHTML = hour + ":";
            minuteEl.innerHTML = minute + ":";
            secondEl.innerHTML = second;
        }
    }, 1000);
}
})();
