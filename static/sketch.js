// somewhere at top of your client JS
let webcamAspect = 1280 / 720;
let webcamWidth;
let webcamHeight;
let webcamImg;
let recorder;
let recordedChunks = [];
let webcamMargin = 40; // pixels from bottom
let webcamBorder = 8;  // optional border thickness


let socket = io();
let hand = {x:0, y:0, size:0, height_max:1000};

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

  // 2) Update your on-screen overlay:
//   coordsEl.innerText = `x: ${data.x.toFixed(3)}, y: ${data.y.toFixed(3)}`;

  // 3) Save for your p5 sketch
  hand.x = data.x;
  hand.y = data.y;
  hand.size = data.size;
  hand.height_max = data.max;
});

let lines = [];
let colorScheme;
function setup() {
    let canvas = createCanvas(1080, 1920);
    canvas.parent('sketch-holder');
    colorScheme = kovach2.palette;
    background(0);
    noFill();

    borderColor = random(colorScheme);

    webcamWidth = width * .8; 
    webcamHeight = webcamWidth / webcamAspect;

    webcamImg = createImg('/video_feed', 'webcam');
    webcamImg.hide();

    for (let y = 0; y < 7; y++) {
        for (let i = 0; i < 100; i++) {
            lines.push(new Wave(random(width), y * - 500));
        }
    }
}

function draw() {
    background(0);
    for (let l of lines ) {
        l.update();
        l.display();
        l.edges();
    }
    push();
    scale(-1, 1); // flip horizontally

    pop();
}   

class Wave {
    constructor(x, y) {
        this.x = x;
        this.y = y;

        this.hist_size = random(100, 500);
        this.history = [];
        this.speedY = 2;
        this.size = 20;
        this.col = random(colorScheme);
    }

    update() {
        this.history.push([this.x, this.y]);
        this.y += this.speedY;
        this.x += -map(hand.x, 0, 1, -10, 10);

        if (this.history.length > this.hist_size) {
            this.history.shift();
        }

        this.size = map(hand.size, 0, hand.height_max, 0, 1) * 40;

    }

    display() {
        stroke(0);
        
        strokeWeight(this.size + 4);
        beginShape();
        for (let h of this.history) {
            vertex(h[0], h[1]);
        }
        endShape();

        stroke(this.col);
        strokeWeight(this.size);
        beginShape();
        for (let h of this.history) {
            vertex(h[0], h[1]);
        }
        endShape();
    }

    edges() {

        if (this.y > height + 1000) {
            this.y = -50;
            this.history = [];
        }
    }

}

function startRecording() {
    const canvasStream = document.querySelector('canvas').captureStream(30);
    recorder = new MediaRecorder(canvasStream);
    recordedChunks = [];

    recorder.ondataavailable = e => {
        if (e.data.size > 0) recordedChunks.push(e.data);
    };

    recorder.onstop = () => {
        const blob = new Blob(recordedChunks, { type: 'video/webm' });
        const url = URL.createObjectURL(blob);

        const a = document.createElement('a');
        a.href = url;
        a.download = 'recording.webm';
        a.click();
    };

    recorder.start();
    console.log("Recording started");
}

function stopRecording() {
    if (recorder && recorder.state === 'recording') {
        recorder.stop();
        console.log("Recording stopped");
    }
}

function keyPressed() {
    if (key === 'r') startRecording();
    if (key === 's') stopRecording();
}