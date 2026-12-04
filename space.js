/* =====================================================================
   space.js  (the outer-space scene at the top of your website)
   =====================================================================
   Draws a starry sky with a faint Milky Way, the glowing edge of the
   Earth's atmosphere along the bottom, and now and then a cosmic ray
   that streaks in and showers when it hits the air.

   It is purely decorative, so you never need to edit this file.
   * Colours come from style.css:  --space (the sky), --background
     (the planet), and --accent (the atmosphere glow and cosmic rays).
   * To remove the scene: in index.html, delete the line
       <canvas class="space" aria-hidden="true"></canvas>
     and the line
       <script src="space.js"></script>
   * Visitors who switched on "reduce motion" in their computer's
     settings see a still picture with no moving cosmic rays.
   ===================================================================== */
{
  // You MAY tweak these numbers if you are curious.
  const SETTINGS = {
    stars: 1,          // how many stars (0.5 = half as many, 2 = twice as many)
    twinkle: true,     // bright stars gently flicker (true or false)
    cosmicRays: true,  // occasional cosmic-ray streaks (true or false)
    rayEvery: 1.8,     // average number of seconds between cosmic rays
    horizon: 64        // how high the Earth's edge rises, in pixels
  };

  const intro  = document.querySelector('.intro');
  const canvas = document.querySelector('.space');

  if (intro && canvas && canvas.getContext) {
    const ctx = canvas.getContext('2d');
    const backdrop = document.createElement('canvas');   // sky + Earth, redrawn only on resize
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let W = 0, H = 0, dpr = 1, earth, colours;
    let stars = [], rays = [], showers = [];
    let onScreen = true, last = 0, nextRay = 1;

    // ---- small helpers ----------------------------------------------
    const rand = (a, b) => a + Math.random() * (b - a);
    const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
    const mix = (c1, c2, t) => c1.map((v, i) => Math.round(v + (c2[i] - v) * t));
    const readColour = (name, fallback) => {
      const probe = document.createElement('span');
      probe.style.color = `var(${name})`;
      document.body.appendChild(probe);
      const nums = getComputedStyle(probe).color.match(/[\d.]+/g);
      probe.remove();
      return nums && nums.length >= 3 ? nums.slice(0, 3).map(Number) : fallback;
    };
    const aboveEarth = (x, y, margin) => Math.hypot(x - earth.x, y - earth.y) > earth.r + margin;

    // ---- everything that only changes when the page is resized -------
    const setup = () => {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      W = intro.clientWidth;
      H = intro.clientHeight;
      for (const c of [canvas, backdrop]) {
        c.width = Math.max(1, Math.round(W * dpr));
        c.height = Math.max(1, Math.round(H * dpr));
      }
      colours = {
        sky:    readColour('--space', [5, 8, 18]),
        ground: readColour('--background', [12, 18, 34]),
        glow:   readColour('--accent', [143, 183, 255])
      };

      // The Earth: a huge circle whose top peeks above the bottom edge.
      // Its highest point sits right of centre; the left end dips lower.
      const peakX = W * 0.62;
      const sag = Math.min(SETTINGS.horizon - 16, W * 0.07);
      const R = (peakX * peakX + sag * sag) / (2 * sag);
      earth = { x: peakX, y: H - SETTINGS.horizon + R, r: R };

      const b = backdrop.getContext('2d');
      b.setTransform(dpr, 0, 0, dpr, 0, 0);

      // night sky
      b.fillStyle = rgba(colours.sky, 1);
      b.fillRect(0, 0, W, H);

      // faint glow of distant gas, top right
      let g = b.createRadialGradient(W * 0.88, H * 0.1, 0, W * 0.88, H * 0.1, Math.max(W, H) * 0.55);
      g.addColorStop(0, rgba(colours.glow, 0.10));
      g.addColorStop(1, rgba(colours.glow, 0));
      b.fillStyle = g;
      b.fillRect(0, 0, W, H);

      // the Milky Way: a soft diagonal band
      const band = { x: W * 0.55, y: H * 0.42, angle: -0.38, width: H * 0.32 };
      b.save();
      b.translate(band.x, band.y);
      b.rotate(band.angle);
      g = b.createLinearGradient(0, -band.width, 0, band.width);
      g.addColorStop(0, 'rgba(200,215,255,0)');
      g.addColorStop(0.5, 'rgba(200,215,255,0.07)');
      g.addColorStop(1, 'rgba(200,215,255,0)');
      b.fillStyle = g;
      b.fillRect(-W * 1.5, -band.width, W * 3, band.width * 2);
      b.restore();

      // many faint stars, half of them crowded into the Milky Way
      const faint = Math.round(W * H / 700 * SETTINGS.stars);
      const cos = Math.cos(band.angle), sin = Math.sin(band.angle);
      for (let i = 0; i < faint; i++) {
        let x, y;
        if (i % 2) {
          const u = rand(-W, W);
          const v = (Math.random() + Math.random() + Math.random() - 1.5) * band.width * 0.5;
          x = band.x + u * cos - v * sin;
          y = band.y + u * sin + v * cos;
        } else {
          x = rand(0, W);
          y = rand(0, H);
        }
        if (x < 0 || x > W || y < 0 || !aboveEarth(x, y, 6)) continue;
        b.fillStyle = `rgba(225,232,255,${rand(0.12, 0.55).toFixed(2)})`;
        b.fillRect(x, y, rand(0.6, 1.2), rand(0.6, 1.2));
      }

      // the atmosphere: a glowing halo above the Earth's edge
      g = b.createRadialGradient(earth.x, earth.y, earth.r - 2, earth.x, earth.y, earth.r + 54);
      g.addColorStop(0, rgba(colours.glow, 0.55));
      g.addColorStop(0.1, rgba(colours.glow, 0.25));
      g.addColorStop(0.45, rgba(colours.glow, 0.06));
      g.addColorStop(1, rgba(colours.glow, 0));
      b.fillStyle = g;
      b.beginPath();
      b.arc(earth.x, earth.y, earth.r + 54, 0, Math.PI * 2);
      b.fill();

      // the planet, in the same colour as the page below it
      g = b.createRadialGradient(earth.x, earth.y, earth.r - 16, earth.x, earth.y, earth.r);
      g.addColorStop(0, rgba(colours.ground, 1));
      g.addColorStop(1, rgba(mix(colours.ground, colours.glow, 0.25), 1));
      b.fillStyle = g;
      b.beginPath();
      b.arc(earth.x, earth.y, earth.r, 0, Math.PI * 2);
      b.fill();

      // thin bright line along the very edge
      b.strokeStyle = rgba(colours.glow, 0.75);
      b.lineWidth = 1.2;
      b.beginPath();
      b.arc(earth.x, earth.y, earth.r, 0, Math.PI * 2);
      b.stroke();

      // a few brighter stars that twinkle (drawn every frame)
      stars = [];
      const bright = Math.round(W * H / 6500 * SETTINGS.stars);
      const tints = [[255, 255, 255], [205, 222, 255], [255, 236, 214]];
      for (let i = 0; i < bright; i++) {
        const x = rand(0, W), y = rand(0, H);
        if (!aboveEarth(x, y, 20)) continue;
        stars.push({
          x, y,
          r: Math.random() < 0.12 ? rand(1.3, 1.8) : rand(0.7, 1.2),
          a: rand(0.5, 1),
          c: tints[i % 7 === 0 ? 2 : i % 3 === 0 ? 1 : 0],
          speed: rand(0.6, 2.2),
          phase: rand(0, 6.3)
        });
      }
      rays = [];
      showers = [];
    };

    // ---- cosmic rays and the air showers they make ----------------------
    const launchRay = () => {
      const angle = rand(-0.55, 0.3);               // tilt away from straight down
      rays.push({
        x: rand(W * 0.05, W * 1.05), y: -30,
        dx: Math.sin(angle), dy: Math.cos(angle),
        speed: rand(650, 950), length: rand(70, 130)
      });
    };

    const update = (t, dt) => {
      if (SETTINGS.cosmicRays && t > nextRay) {
        launchRay();
        nextRay = t + SETTINGS.rayEvery * rand(0.5, 1.5);
      }
      for (const ray of rays) {
        ray.x += ray.dx * ray.speed * dt;
        ray.y += ray.dy * ray.speed * dt;
        if (!aboveEarth(ray.x, ray.y, 26)) {            // reached the upper atmosphere
          ray.done = true;
          const branches = [];
          const n = Math.round(rand(6, 11));
          for (let i = 0; i < n; i++) branches.push({ turn: rand(-0.4, 0.4), length: rand(24, 64) });
          showers.push({ x: ray.x, y: ray.y, dx: ray.dx, dy: ray.dy, born: t, branches });
        }
        if (ray.y > H + 40) ray.done = true;
      }
      rays = rays.filter((ray) => !ray.done);
      showers = showers.filter((s) => t - s.born < 1);
    };

    // ---- draw one frame -------------------------------------------------
    const draw = (t) => {
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(backdrop, 0, 0);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      for (const s of stars) {
        const a = (SETTINGS.twinkle && !still) ? s.a * (0.6 + 0.4 * Math.sin(t * s.speed + s.phase)) : s.a;
        ctx.fillStyle = rgba(s.c, a);
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
        if (s.r > 1.3) {                                  // small sparkle on the brightest
          ctx.fillStyle = rgba(s.c, a * 0.3);
          ctx.fillRect(s.x - s.r * 3.5, s.y - 0.35, s.r * 7, 0.7);
          ctx.fillRect(s.x - 0.35, s.y - s.r * 3.5, 0.7, s.r * 7);
        }
      }

      const head = mix(colours.glow, [255, 255, 255], 0.6);
      for (const ray of rays) {
        const tx = ray.x - ray.dx * ray.length, ty = ray.y - ray.dy * ray.length;
        const g = ctx.createLinearGradient(tx, ty, ray.x, ray.y);
        g.addColorStop(0, rgba(colours.glow, 0));
        g.addColorStop(1, rgba(head, 0.85));
        ctx.strokeStyle = g;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(tx, ty);
        ctx.lineTo(ray.x, ray.y);
        ctx.stroke();
      }

      for (const s of showers) {
        const age = t - s.born;
        const grow = Math.min(1, age / 0.3), fade = 1 - age;
        const flash = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, 34);
        flash.addColorStop(0, rgba(head, 0.4 * fade));
        flash.addColorStop(1, rgba(colours.glow, 0));
        ctx.fillStyle = flash;
        ctx.fillRect(s.x - 34, s.y - 34, 68, 68);
        ctx.strokeStyle = rgba(head, 0.55 * fade);
        ctx.lineWidth = 0.8;
        ctx.beginPath();
        for (const br of s.branches) {
          const c = Math.cos(br.turn), sn = Math.sin(br.turn);
          const ex = s.dx * c - s.dy * sn, ey = s.dx * sn + s.dy * c;
          ctx.moveTo(s.x, s.y);
          ctx.lineTo(s.x + ex * br.length * grow, s.y + ey * br.length * grow);
        }
        ctx.stroke();
      }
    };

    // ---- start ------------------------------------------------------------
    const loop = (ms) => {
      const t = ms / 1000;
      if (onScreen) {
        update(t, Math.min(0.05, t - last));
        draw(t);
      }
      last = t;
      requestAnimationFrame(loop);
    };

    setup();
    draw(0);
    const resizeWatcher = new ResizeObserver(() => { setup(); draw(last); });
    resizeWatcher.observe(intro);

    if (!still) {
      const viewWatcher = new IntersectionObserver((entries) => { onScreen = entries[0].isIntersecting; });
      viewWatcher.observe(intro);
      requestAnimationFrame(loop);
    }
  }
}
