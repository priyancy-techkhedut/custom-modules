$(document).ready(function(){
    $("div").click(function(){
        alert("invoked");});
    } );


$(document).ready(function(){
    $("div").click(function(){
        alert(" double invoked");});
    } );

// Ajax example
$("#ajax").click(function(){
    $("#p1").load("demo.html");
});

