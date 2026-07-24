// JSDOM setup for Three.js and Chart.js compatibility
// Mock WebGL context since jsdom doesn't support canvas
HTMLCanvasElement.prototype.getContext = () => null;

// Mock ResizeObserver
global.ResizeObserver = class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// Mock requestAnimationFrame
global.requestAnimationFrame = (cb) => setTimeout(cb, 0);
global.cancelAnimationFrame = (id) => clearTimeout(id);

// Mock Three.js globals that might be accessed from CDN
global.THREE = {
  Scene: class {},
  PerspectiveCamera: class {},
  WebGLRenderer: class {
    setSize() {}
    setPixelRatio() {}
    render() {}
    domElement: document.createElement('canvas'),
  },
  SphereGeometry: class {},
  MeshBasicMaterial: class {},
  Mesh: class {},
  PointsMaterial: class {},
  Points: class {},
  BufferGeometry: class {},
  Float32BufferAttribute: class {},
  AdditiveBlending: 1,
  Color: class {
    setHSL() {}
  },
};

// Mock Chart.js globals
global.Chart = class {
  constructor() { this.destroy = () => {}; }
  static register() {}
};

// Mock GSAP globals
global.gsap = {
  to: () => ({ kill: () => {} }),
  from: () => ({ kill: () => {} }),
  timeline: () => ({
    to: () => ({}),
    from: () => ({}),
    kill: () => {},
  }),
};
