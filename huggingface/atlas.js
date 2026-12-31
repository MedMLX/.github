(async function () {
  const root = document.querySelector('#atlas'),
    $ = (s) => root.querySelector(s);
  // A one-line JSON directory precedes three gzip blocks, all in display order.
  const response = await fetch('./atlas.bin');
  if (!response.ok) throw Error('Demo asset ' + response.status);
  const bytes = new Uint8Array(await response.arrayBuffer());
  const headerEnd = bytes.indexOf(10);
  if (headerEnd < 0) throw Error('Missing demo directory');
  const {
    width: W,
    height: H,
    count: N,
    labels,
    blocks,
    spacing,
  } = JSON.parse(new TextDecoder().decode(bytes.subarray(0, headerEnd)));
  if (!Array.isArray(blocks) || blocks.length !== 3 || !blocks.every(n => Number.isSafeInteger(n) && n > 0)) {
    throw Error('Invalid demo directory');
  }
  let start = headerEnd + 1;
  const [ct, total, muscle] = await Promise.all(
    blocks.map(async (length) => {
      const block = bytes.subarray(start, start + length);
      start += length;
      const stream = new Blob([block]).stream().pipeThrough(new DecompressionStream('gzip'));
      return new Uint8Array(await new Response(stream).arrayBuffer());
    }),
  );
  if (
    start !== bytes.length ||
    ct.length !== W * H * N ||
    total.length < ct.length ||
    muscle.length < ct.length
  )
    throw Error('Incomplete demo data');
  const model = $('#body3d'),
    scan = $('#axial'),
    slider = $('input'),
    menu = $('select');
  // Each pixel must identify exactly one structure during color picking.
  let gl = model.getContext('webgl2', { alpha: false, antialias: false });
  let mode = 0,
    z = 106,
    angle = -0.24,
    selected = 0,
    hidden = false,
    spinning = false,
    playing = false;
  const buttons = [...root.querySelectorAll('.sets button')],
    get = (i) => labels[i - 1];
  const size = W * H,
    field = () => (mode === 1 ? muscle : total);
  const ctx = scan.getContext('2d', { alpha: false });
  scan.width = W;
  scan.height = H;
  slider.max = N - 1;
  const img = ctx.createImageData(W, H);
  let program,
    uniforms = {},
    half = 312;
  function useSlices() {
    gl = null;
    root.classList.add('nogl');
    $('h2').textContent = 'Explore a CT';
    $('.hint').textContent =
      'Select a label to jump to its largest slice. Reload with WebGL 2 for the 3D view.';
  }
  model.addEventListener('webglcontextlost', () => {
    spin(false);
    useSlices();
  });
  if (gl) {
    program = gl.createProgram();
    function shader(type, source) {
      const s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(program, s);
    }
    shader(
      gl.VERTEX_SHADER,
      `#version 300 es
      layout(location=0) in vec3 p;
      layout(location=1) in vec3 n;
      layout(location=2) in float ao;
      uniform vec2 scale,cs;
      out vec3 normal;
      out float occ;
      void main(){
        mat3 turn=mat3(cs.x,0.,-cs.y, 0.,1.,0., cs.y,0.,cs.x);
        vec3 v=turn*p/60.;
        gl_Position=vec4(v.xy*scale,-v.z/400.,1.);
        normal=turn*n; occ=ao;
      }`,
    );
    shader(
      gl.FRAGMENT_SHADER,
      `#version 300 es
      precision highp float;
      uniform vec3 color;
      uniform float pick;
      in vec3 normal;
      in float occ;
      out vec4 frag;
      void main(){
        if(pick>=0.) {frag=vec4(pick,0.,0.,1.);return;}
        vec3 n=normalize(normal);
        float key=max(0.,dot(n,normalize(vec3(-.58,.83,.72))));
        float fill=max(0.,dot(n,normalize(vec3(.95,.25,.32))));
        float spec=pow(max(0.,dot(n,normalize(vec3(-.3,.34,1.)))),32.);
        float rim=pow(1.-abs(n.z),3.);
        frag=vec4((color*(.34+.78*key+.24*fill)+.21*spec+.13*rim)*occ,1.);
      }`,
    );
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    gl.enable(gl.DEPTH_TEST);
    gl.disable(gl.DITHER);
    for (const k of ['color', 'scale', 'cs', 'pick']) uniforms[k] = gl.getUniformLocation(program, k);
    // Each block starts with a voxel label map. Each surface then stores 10 bytes per
    // vertex (XYZ, normal, ambient occlusion), followed by 16-bit triangle indices.
    for (const bytes of [total, muscle]) {
      let offset = size * N;
      for (const item of labels.filter((d) => (d.mode === 1) === (bytes === muscle))) {
        item.vao = gl.createVertexArray();
        gl.bindVertexArray(item.vao);
        for (const [target, n] of [
          [gl.ARRAY_BUFFER, item.v * 10],
          [gl.ELEMENT_ARRAY_BUFFER, item.f * 2],
        ]) {
          gl.bindBuffer(target, gl.createBuffer());
          gl.bufferData(target, bytes.subarray(offset, offset + n), gl.STATIC_DRAW);
          offset += n;
        }
        gl.vertexAttribPointer(0, 3, gl.SHORT, false, 10, 0);
        gl.vertexAttribPointer(1, 3, gl.BYTE, true, 10, 6);
        gl.vertexAttribPointer(2, 1, gl.UNSIGNED_BYTE, true, 10, 9);
        for (let i = 0; i < 3; i++) gl.enableVertexAttribArray(i);
      }
      if (offset !== bytes.length) throw Error('Mesh buffer length');
    }
  } else useSlices();
  function draw(picking = false) {
    if (!gl) return;
    const aspect = model.width / model.height;
    half = Math.max(312, 206 / aspect);
    gl.viewport(0, 0, model.width, model.height);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform2f(uniforms.cs, Math.cos(angle), Math.sin(angle));
    gl.uniform2f(uniforms.scale, 1 / (half * aspect), 1 / half);
    function paint(d, dim) {
      gl.bindVertexArray(d.vao);
      gl.uniform1f(uniforms.pick, picking ? (d.mode === mode ? d.i : 0) / 255 : -1);
      gl.uniform3fv(uniforms.color, dim ? [0.23, 0.235, 0.25] : d.rgb.map((x) => x / 255));
      gl.drawElements(gl.TRIANGLES, d.f, gl.UNSIGNED_SHORT, 0);
    }
    for (const d of labels)
      if (d.i !== selected && (d.mode === mode || (mode === 0 && d.mode === 2)))
        paint(d, selected || d.mode !== mode);
    if (selected) {
      gl.clear(gl.DEPTH_BUFFER_BIT);
      paint(get(selected), false);
    }
    line();
  }
  function line() {
    $('.slice-line').style.top = 50 - ((z - (N - 1) / 2) * spacing * 50) / half + '%';
  }
  function slice() {
    const mask = field(),
      offset = size * z;
    let seen = false;
    for (let k = 0; k < size; k++) {
      const j = k + offset,
        id = mask[j],
        val = ct[j],
        d = get(id);
      const show = d && d.mode === mode && (!selected || id === selected);
      if (show) seen = true;
      for (let c = 0; c < 3; c++) img.data[4 * k + c] = !hidden && show ? val * 0.3 + d.rgb[c] * 0.77 : val;
      img.data[4 * k + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    line();
    slider.value = z;
    slider.setAttribute('aria-valuetext', 'Slice ' + (z + 1) + ' of ' + N);
    $('#current').textContent = z + 1 + ' / ' + N;
    $('#plane').textContent = selected && !seen ? 'Outside label' : 'Axial CT';
    $('#finding').textContent = selected
      ? get(selected).name +
        ' · ' +
        get(selected).ml.toLocaleString('en-US') +
        ' mL across the scan excerpt'
      : (mode === 1 ? 'MuscleMap' : 'TotalSegmentator') + ' · ' + (menu.options.length - 1) + ' structures';
  }
  const press = (b, on) => b.setAttribute('aria-pressed', String(on));
  function hide(on) {
    hidden = on;
    press($('.unmask'), on);
    $('.unmask').textContent = on ? 'Show labels' : 'Hide labels';
    slice();
  }
  const node = id => document.getElementById(id);
  const setup = 'uv venv --python 3.13\nsource .venv/bin/activate\nuv pip install "medmlx[all,mcp]==0.17.0"\ncurl -fL -o ct.nii.gz https://raw.githubusercontent.com/wasserth/TotalSegmentator/d89e47f73d24f5fba732a715aeb6fdc0ae34526b/tests/reference_files/example_ct_sm.nii.gz';
  node('setup').textContent = setup;
  let timer;
  function localRecipe(id) {
    const muscle = 'medmlx run musclemap image_path=ct.nii.gz output_dir=muscle';
    const [title, command, result, guide, text, second, more] =
      mode === 0 && get(id)?.original === 5 ? ['Measure liver volume on your Mac',
        'medmlx run measure image_path=ct.nii.gz preset=liver output_dir=liver\nhead -2 liver/measurements.csv',
        'The small CT contains part of the liver. Expect 1,042.47 mL in the CSV. The viewer above shows another scan.',
        'dicom-liver', 'Measure a DICOM series', 'codex-imaging', 'Verify the CSV with Codex'] :
      mode === 1 && [5121, 5122].includes(get(id)?.original) ? ['Measure both psoas muscles on your Mac',
        muscle + '\nmedmlx run measure image_path=ct.nii.gz mask_path=muscle/mask.nii.gz \'labels:={"5121":"left psoas","5122":"right psoas"}\' output_dir=psoas',
        'In psoas/measurements.csv, the small sample spans 14.688 mL of left psoas and 11.124 mL of right psoas.',
        'muscle-volume', 'Check both measurements', 'ct-python', 'Check mask coordinates'] :
      mode === 1 ? ['Segment muscles on your Mac', muscle,
        'Open muscle/mask.nii.gz over the small CT. This short scan contains 10 of 113 possible labels.',
        'muscle-volume', 'Measure psoas volume', 'ct-python', 'Check mask coordinates'] :
      ['Run TotalSegmentator on your Mac', 'medmlx run totalsegmentator image_path=ct.nii.gz mode=fast output_dir=fast',
       'The small scan has 40 foreground labels in fast/mask.nii.gz. A structure selected above may fall outside its range.',
       'totalsegmentator-mac', 'Check the mask', 'ct-python', 'Run in Python'];
    node('local-title').textContent = title;
    node('cmd').textContent = command;
    node('result').textContent = result;
    for (const [name, slug, label] of [['steps', guide, text], ['other', second, more]]) {
      node(name).href = 'https://medmlx.org/workflows/' + slug + '/';
      node(name).textContent = label;
    }
    clearTimeout(timer);
    node('copy').textContent = 'Copy commands';
  }
  node('copy').onclick = async () => {
    const command = node('cmd').textContent;
    try {
      await navigator.clipboard.writeText(setup + '\n' + command);
      if (command !== node('cmd').textContent) return;
      node('copy').textContent = 'Copied';
    } catch {
      node('setup').closest('details').open = true;
      node('copy').textContent = 'Select text below';
    }
    clearTimeout(timer);
    timer = setTimeout(() => (node('copy').textContent = 'Copy commands'), 2300);
  };

  function pick(id) {
    play(false);
    selected = id;
    localRecipe(id);
    menu.value = String(id);
    if (id) z = get(id).z;
    hide(false);
    draw();
  }
  function group(i) {
    mode = i;
    buttons.forEach((b, j) => press(b, i === j));
    menu.replaceChildren(new Option(['All organs and vessels', 'All muscles', 'All bones'][mode], '0'));
    for (const d of labels.filter((d) => d.mode === i).sort((a, b) => a.name.localeCompare(b.name)))
      menu.add(new Option(d.name, d.i));
    pick(0);
  }
  function hit(e, canvas) {
    const r = canvas.getBoundingClientRect();
    // Pointer capture can end outside the canvas. Never index into the next slice.
    if (e.clientX < r.left || e.clientY < r.top || e.clientX >= r.right || e.clientY >= r.bottom) return null;
    return [
      Math.floor(((e.clientX - r.left) * canvas.width) / r.width),
      Math.floor(((e.clientY - r.top) * canvas.height) / r.height),
    ];
  }
  scan.onclick = (e) => {
    if (hidden) return;
    const position = hit(e, scan);
    if (!position) return;
    const [x, y] = position,
      i = field()[size * z + y * W + x];
    // Isolating a region hides other labels. Tapping again restores the layer.
    pick(!selected && get(i)?.mode === mode ? i : 0);
  };
  let drag = null;
  model.onpointerdown = (e) => {
    spin(false);
    model.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, a: angle };
  };
  model.onpointermove = (e) => {
    if (drag) {
      angle = drag.a + (e.clientX - drag.x) * 0.012;
      draw();
    }
  };
  model.onpointercancel = () => (drag = null);
  model.onpointerup = (e) => {
    const position = hit(e, model);
    if (gl && drag && position && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 5) {
      const [x, y] = position,
        pixel = new Uint8Array(4);
      draw(true);
      gl.readPixels(x, model.height - 1 - y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      const id = pixel[0];
      pick(get(id)?.mode === mode && id !== selected ? id : 0);
    }
    drag = null;
  };
  model.onkeydown = (e) => {
    if (['ArrowRight', 'ArrowLeft'].includes(e.key)) {
      e.preventDefault();
      spin(false);
      angle += e.key === 'ArrowLeft' ? -0.16 : 0.16;
      draw();
    }
  };
  let last = 0,
    elapsed = 0,
    frame = 0;
  function animate(t) {
    frame = 0;
    const dt = Math.min(80, t - last);
    last = t;
    if (spinning) {
      angle += dt * 0.00065;
      draw();
    }
    if (playing && (elapsed += dt) > 95) {
      elapsed = 0;
      z = (z + 1) % N;
      slice();
    }
    schedule();
  }
  function schedule() {
    if ((spinning || playing) && !frame) frame = requestAnimationFrame(animate);
  }
  function spin(on) {
    spinning = on;
    press($('.rotate'), on);
    schedule();
  }
  function play(on) {
    playing = on;
    const b = $('.play');
    b.title = on ? 'Pause slices' : 'Play slices';
    b.setAttribute('aria-label', b.title);
    b.querySelector('path').setAttribute('d', on ? 'M4 2H8V16H4Z M11 2H15V16H11Z' : 'M4 2L16 9L4 16Z');
    schedule();
  }
  $('.unmask').onclick = () => hide(!hidden);
  $('.rotate').onclick = () => spin(!spinning);
  $('.play').onclick = () => play(!playing);
  menu.onchange = () => pick(+menu.value);
  buttons.forEach((b, i) => (b.onclick = () => group(i)));
  slider.oninput = () => {
    play(false);
    z = +slider.value;
    slice();
  };
  function reset() {
    angle = -0.24;
    z = 106;
    spin(false);
    group(0);
  }
  $('.reset').onclick = reset;
  document.querySelector('#atlas-status').hidden = true;
  root.hidden = false;
  function resize() {
    const ratio = Math.min(3, Math.max(2, devicePixelRatio));
    model.width = Math.max(1, model.clientWidth * ratio);
    model.height = Math.max(1, model.clientHeight * ratio);
    draw();
  }
  reset();
  const target = new Map([
    ['liver', 'Liver'], ['psoas', 'Left psoas major'], ['bones', 'Sacrum'],
  ]).get(location.hash.slice(1));
  const opening = labels.find(d => d.name === target);
  if (opening) {
    group(opening.mode);
    pick(opening.i);
    requestAnimationFrame(() => root.scrollIntoView());
  }
  resize();
  new ResizeObserver(resize).observe(model);
  new IntersectionObserver((entries) => {
    if (!entries[0].isIntersecting) {
      spin(false);
      play(false);
    }
  }).observe(root);
  node('sample').hidden = true;
  node('local').hidden = false;
})().catch((err) => {
  console.error(err);
  document.querySelector('#atlas').hidden = true;
  const status = document.querySelector('#atlas-status');
  status.hidden = false;
  status.textContent = 'The interactive CT could not load. Reload this page or use the sample CT below.';
});
