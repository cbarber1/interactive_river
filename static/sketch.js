// somewhere at top of your client JS
let socket = io();
let hand = {x:0, y:0};

// create a little overlay to show coords
const coordsEl = document.createElement('div');
coordsEl.style.position = 'absolute';
coordsEl.style.top = '10px';
coordsEl.style.right = '10px';
coordsEl.style.color = '#fff';
coordsEl.style.background = 'rgba(0,0,0,0.5)';
coordsEl.style.padding = '5px';
coordsEl.style.borderRadius = '4px';
document.body.appendChild(coordsEl);

socket.on('hand', data => {
  // 1) Print to the browser console:
  console.log('Hand coords:', data.x, data.y);

  // 2) Update your on-screen overlay:
  coordsEl.innerText = `x: ${data.x.toFixed(3)}, y: ${data.y.toFixed(3)}`;

  // 3) Save for your p5 sketch
  hand.x = data.x;
  hand.y = data.y;
});

let colorScheme;
function setup() {
    let canvas = createCanvas(640, 480);
    canvas.parent('sketch-holder');
    colorScheme = kovach2.palette;
    background(0);
}

function draw() {
    fill(random(colorScheme));
    if (hand.x > 0) {
        ellipse(hand.x * width, hand.y * height, 50, 50);
    }
}