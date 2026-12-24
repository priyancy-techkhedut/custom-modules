
let a = 3;
let v = 9;
let c = a < v ? "true" : "false";
console.log(c);


const greet = (user) => {
      const name = user? user.name : "stranger";
      return `Hello, ${name}`;
   };
   
console.log(greet("paul"));

console.log(typeof 44);

let x = "j";
console.log(x);


function merge() {
         let final = "";
         for (let p = 0; p < arguments.length; p++) {
            final += arguments[p] + " ";
         }
         return final;
      }
let ans = merge("Hi", "I", "am", "John!");
console.log(ans);

// function constructor
const func = new Function("p", "q", "return p * q");
f = func(3,5);
console.log(f);

//self invoked function
(function (name) {
   console.log(`Welcome to ${name}`);
})("Tutorials Point !");

// arrow function
const sum = (k, l) => { return k + l};
console.log(sum(2,4));


// destructing
function watch({price}) {
   console.log(price);
}
const obj = { price: 900}
watch(obj);