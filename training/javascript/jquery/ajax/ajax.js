// Json data
$("#json").click(function(){
    $.getJSON("ajax.json", function(jd){
        $("#p2").html(jd.name + "<br>");
        $("#p2").append(jd.Age);
    });
});