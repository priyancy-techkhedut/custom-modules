const num = {
    "num1": 1,
    "num2": 2
}

for (const [k, v] of Object.entries(num)) {
    console.log(k,v);
}

// geter method and also for add property
Object.defineProperty(num, "setitem", {
    set: function(value){
        this.num3 = value;
    },
})
console.log(num.setitem = 3);

// upadate prototype
String.prototype.toLowerCase = function () {
    return this.toUpperCase();
}
let str = "moon";
console.log(str.toLowerCase());


const parent = {
    child: {
        name: "Smith",
    }
}
const names = parent.child.name;
console.log(names);

var name = "shone";
console.log(window.name);