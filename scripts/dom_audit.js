(() => {
  const LIMITS = {
    contrast: 30,
    nonTextContrast: 20,
    targets: 25,
    a11y: 25,
    samples: 12,
  };

  // 利用离屏 1x1 Canvas 让浏览器原生将 oklch/hsl/color-mix/p3 等任意 CSS Color 4 转为精确 sRGB
  const probeCanvas = document.createElement('canvas');
  probeCanvas.width = 1;
  probeCanvas.height = 1;
  const probeCtx = probeCanvas.getContext('2d', { willReadFrequently: true });
  const colorCache = new Map();

  function parseCssColor(raw) {
    if (!raw) return null;
    const key = raw.trim();
    if (!key || key === 'transparent' || key === 'rgba(0, 0, 0, 0)') {
      return { r: 0, g: 0, b: 0, a: 0 };
    }
    if (colorCache.has(key)) {
      return colorCache.get(key);
    }
    const fastMatch = key.match(
      /^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,/\s]+([\d.]+%?))?\s*\)$/i
    );
    if (fastMatch) {
      const aToken = fastMatch[4];
      const alpha = aToken === undefined
        ? 1
        : aToken.endsWith('%')
          ? parseFloat(aToken) / 100
          : parseFloat(aToken);
      const parsed = {
        r: parseFloat(fastMatch[1]),
        g: parseFloat(fastMatch[2]),
        b: parseFloat(fastMatch[3]),
        a: Math.max(0, Math.min(1, alpha)),
      };
      colorCache.set(key, parsed);
      return parsed;
    }
    if (!probeCtx) return null;
    probeCtx.clearRect(0, 0, 1, 1);
    probeCtx.fillStyle = '#010203';
    probeCtx.fillStyle = key;
    probeCtx.fillRect(0, 0, 1, 1);
    const data = probeCtx.getImageData(0, 0, 1, 1).data;
    const parsed = { r: data[0], g: data[1], b: data[2], a: data[3] / 255 };
    colorCache.set(key, parsed);
    return parsed;
  }

  function extractGradientColors(bgImageStr) {
    if (!bgImageStr || !bgImageStr.includes('gradient(')) return [];
    const tokenRegex = /#[0-9a-fA-F]{3,8}\b|(?:rgba?|hsla?|oklch|oklab|color|color-mix)\([^()]*(?:\([^()]*\)[^()]*)*\)/g;
    const matches = bgImageStr.match(tokenRegex) || [];
    const stops = [];
    for (const token of matches) {
      const c = parseCssColor(token);
      if (c) stops.push(c);
    }
    return stops;
  }

  function composite(fg, bg) {
    const a = Math.max(0, Math.min(1, fg.a));
    return {
      r: a * fg.r + (1 - a) * bg.r,
      g: a * fg.g + (1 - a) * bg.g,
      b: a * fg.b + (1 - a) * bg.b,
      a: 1,
    };
  }

  function toHex(c) {
    const hex = (n) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, '0').toUpperCase();
    return `#${hex(c.r)}${hex(c.g)}${hex(c.b)}`;
  }

  function luminance(c) {
    const lin = (v) => {
      const s = v / 255;
      return s <= 0.04045 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
  }

  function contrastRatio(c1, c2) {
    const l1 = luminance(c1);
    const l2 = luminance(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }

  function apcaContrastLc(fg, bg) {
    const softClamp = (y) => (y < 0 ? 0 : y < 0.022 ? y + Math.pow(0.022 - y, 1.414) : y);
    const toY = (c) =>
      softClamp(
        0.2126729 * Math.pow(Math.max(0, Math.min(255, c.r)) / 255, 2.4) +
          0.7151522 * Math.pow(Math.max(0, Math.min(255, c.g)) / 255, 2.4) +
          0.0721750 * Math.pow(Math.max(0, Math.min(255, c.b)) / 255, 2.4)
      );
    const yTxt = toY(fg);
    const yBg = toY(bg);
    if (Math.abs(yBg - yTxt) < 0.0005) return 0;
    if (yBg > yTxt) {
      const sapc = (Math.pow(yBg, 0.56) - Math.pow(yTxt, 0.57)) * 1.14;
      return sapc < 0.1 ? 0 : Math.round((sapc - 0.027) * 1000) / 10;
    }
    const sapc = (Math.pow(yBg, 0.65) - Math.pow(yTxt, 0.62)) * 1.14;
    return sapc > -0.1 ? 0 : Math.round((sapc + 0.027) * 1000) / 10;
  }

  function detectCanvasFallback() {
    const rootStyle = getComputedStyle(document.documentElement);
    const bodyStyle = getComputedStyle(document.body);
    const rootBg = parseCssColor(rootStyle.backgroundColor);
    const bodyBg = parseCssColor(bodyStyle.backgroundColor);
    if ((rootBg && rootBg.a > 0.05) || (bodyBg && bodyBg.a > 0.05)) {
      return { color: { r: 255, g: 255, b: 255, a: 1 }, inferredDarkCanvas: false };
    }
    const scheme = (rootStyle.colorScheme || bodyStyle.colorScheme || '').toLowerCase();
    const bodyText = parseCssColor(bodyStyle.color);
    const prefersDark = scheme.includes('dark') && (!scheme.includes('light') || (bodyText && luminance(bodyText) > 0.5));
    if (prefersDark || (bodyText && luminance(bodyText) > 0.65)) {
      return { color: { r: 18, g: 18, b: 18, a: 1 }, inferredDarkCanvas: true };
    }
    return { color: { r: 255, g: 255, b: 255, a: 1 }, inferredDarkCanvas: false };
  }

  const canvasBase = detectCanvasFallback();

  function isScreenReaderOnly(style, rect) {
    if (rect.width > 2 || rect.height > 2) return false;
    const clipped = (style.clip && style.clip !== 'auto') || (style.clipPath && style.clipPath !== 'none');
    const hiddenOverflow = style.overflow === 'hidden' || style.overflowX === 'hidden' || style.overflowY === 'hidden';
    return style.position === 'absolute' && (clipped || hiddenOverflow);
  }

  function isPerceivable(el, style, rect) {
    if (!el || !style) return false;
    if (style.display === 'none' || style.visibility === 'hidden') return false;
    if (parseFloat(style.opacity) === 0) return false;
    if (rect.width <= 0.5 || rect.height <= 0.5) return false;
    if (el.closest('[aria-hidden="true"], [hidden], template, svg')) return false;
    if (isScreenReaderOnly(style, rect)) return false;
    return true;
  }

  function shortSelector(el) {
    if (!el || el.nodeType !== 1) return '';
    if (el.id) return `#${el.id}`;
    const tag = el.tagName.toLowerCase();
    const cls = typeof el.className === 'string'
      ? el.className.trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.')
      : '';
    return cls ? `${tag}.${cls}` : tag;
  }

  function isFooterOrAuxiliaryZone(el) {
    return Boolean(el.closest('footer, [role="contentinfo"], small, figcaption'));
  }

  // 自顶向下合成背景层，同时对 CSS 渐变提取全部色标计算极值背景集，消除渐变按钮/卡片对比度盲区
  function resolveBackdrop(el, includeSelfBg) {
    const chain = [];
    let cur = includeSelfBg ? el : el.parentElement;
    while (cur && cur.nodeType === 1) {
      chain.push(cur);
      cur = cur.parentElement;
    }
    chain.reverse();

    let acc = canvasBase.color;
    let candidateSurfaces = [acc];
    let hasImageUrlBg = false;

    for (const node of chain) {
      const st = getComputedStyle(node);
      const op = parseFloat(st.opacity);
      const layerOpacity = Number.isFinite(op) ? op : 1;
      const bg = parseCssColor(st.backgroundColor);

      if (bg && bg.a > 0) {
        const layer = { r: bg.r, g: bg.g, b: bg.b, a: bg.a * layerOpacity };
        acc = composite(layer, acc);
        candidateSurfaces = candidateSurfaces.map((s) => composite(layer, s));
      }

      const bgImg = st.backgroundImage;
      if (bgImg && bgImg !== 'none') {
        if (bgImg.includes('url(')) {
          hasImageUrlBg = true;
        }
        const gradStops = extractGradientColors(bgImg);
        if (gradStops.length > 0) {
          const nextSurfaces = [];
          for (const stop of gradStops) {
            const stopLayer = { r: stop.r, g: stop.g, b: stop.b, a: stop.a * layerOpacity };
            nextSurfaces.push(composite(stopLayer, acc));
          }
          candidateSurfaces = nextSurfaces;
          acc = nextSurfaces[0];
        }
      }
    }
    return { primaryColor: acc, candidateSurfaces, hasImageUrlBg };
  }

  function resolveSubtreeOpacity(el) {
    let op = 1;
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const v = parseFloat(getComputedStyle(cur).opacity);
      if (Number.isFinite(v)) op *= v;
      cur = cur.parentElement;
    }
    return op;
  }

  function hasDirectText(el) {
    for (const node of el.childNodes) {
      if (node.nodeType === 3 && node.textContent && node.textContent.trim().length > 0) {
        return true;
      }
    }
    return false;
  }

  function isLargeText(fontSizePx, fontWeight) {
    const weight = parseInt(fontWeight, 10) || (fontWeight === 'bold' ? 700 : 400);
    return fontSizePx >= 24 || (weight >= 700 && fontSizePx >= 18.66);
  }

  const bodyStyle = getComputedStyle(document.body);
  const viewportHeight = Math.max(1, window.innerHeight);
  const dpr = window.devicePixelRatio || 1;
  const meta = {
    url: location.href,
    title: document.title,
    viewportWidth: window.innerWidth,
    viewportHeight: window.innerHeight,
    dpr,
    scrollWidth: document.documentElement.scrollWidth,
    scrollHeight: document.documentElement.scrollHeight,
    horizontalOverflowPx: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
    isMobileViewport: window.innerWidth < 600,
    inferredDarkCanvas: canvasBase.inferredDarkCanvas,
    loadedFonts: document.fonts
      ? Array.from(new Set(Array.from(document.fonts).filter((f) => f.status === 'loaded').map((f) => f.family))).slice(0, 15)
      : [],
  };

  const fontSizeCounts = new Map();
  const fontFamilyCounts = new Map();
  const radiusCounts = new Map();
  const spacingOffGrid = new Map();
  const contrastIssues = [];
  const textOverImageRisks = [];
  const nonTextContrastIssues = [];
  const smallTextSamples = [];
  const clippedDescenderRisks = [];
  const inlineCodeSizeMismatch = [];
  const wideMeasureParagraphs = [];
  const nestedRadiusIssues = [];
  const mediaIssues = [];
  const occlusionIssues = [];
  const alignmentBuckets = new Map();
  const alignmentElements = [];
  const seenContrastKeys = new Set();
  let horizontalDividerCount = 0;

  const allElements = Array.from(document.querySelectorAll('body *'));

  for (const el of allElements) {
    const tag = el.tagName.toLowerCase();
    if (['script', 'style', 'noscript', 'svg', 'path', 'meta', 'link', 'canvas'].includes(tag)) continue;
    const st = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    if (!isPerceivable(el, st, rect)) continue;

    // 采集宏观垂直对齐左边缘（主要区块、标题、卡片、段落）
    if (
      ['section', 'article', 'header', 'footer', 'nav', 'h1', 'h2', 'p', 'div'].includes(tag) &&
      rect.width >= 160 &&
      rect.left >= 8 &&
      rect.left < window.innerWidth * 0.45 &&
      st.position !== 'fixed'
    ) {
      const hasVisualBox =
        ['h1', 'h2', 'p', 'section', 'article'].includes(tag) ||
        (parseCssColor(st.backgroundColor)?.a || 0) > 0.05 ||
        (parseFloat(st.borderLeftWidth) || 0) > 0;
      if (hasVisualBox) {
        const leftPx = Math.round(rect.left);
        const bucketKey = Math.round(leftPx / 2) * 2;
        alignmentBuckets.set(bucketKey, (alignmentBuckets.get(bucketKey) || 0) + 1);
        let parentBoxLeftPx = null;
        let expectedFromParentPaddingPx = null;
        if (el.parentElement && el.parentElement !== document.body) {
          const pRect = el.parentElement.getBoundingClientRect();
          const pSt = getComputedStyle(el.parentElement);
          const pInset = (parseFloat(pSt.borderLeftWidth) || 0) + (parseFloat(pSt.paddingLeft) || 0);
          if (pInset > 0) {
            parentBoxLeftPx = Math.round(pRect.left);
            expectedFromParentPaddingPx = Math.round(pRect.left + pInset);
          }
        }
        if (alignmentElements.length < 150) {
          alignmentElements.push({
            selector: shortSelector(el),
            leftPx,
            topPx: Math.round(rect.top),
            parentBoxLeftPx,
            expectedFromParentPaddingPx,
          });
        }
      }
    }

    // 图片拉伸变形（naturalWidth/naturalHeight 失配）与低清放大模糊检测
    if (tag === 'img') {
      if (!el.hasAttribute('alt')) {
        // missingAlt 在下方汇总
      }
      if (el.complete && el.naturalWidth > 0 && el.naturalHeight > 0 && rect.width >= 32 && rect.height >= 32) {
        const naturalRatio = el.naturalWidth / el.naturalHeight;
        const renderRatio = rect.width / rect.height;
        const ratioDrift = Math.abs(renderRatio - naturalRatio) / naturalRatio;
        const fit = (st.objectFit || 'fill').toLowerCase();
        if (ratioDrift > 0.09 && !['cover', 'contain', 'scale-down'].includes(fit) && mediaIssues.length < LIMITS.samples) {
          mediaIssues.push({
            type: 'aspect-ratio-distortion',
            selector: shortSelector(el),
            naturalSize: `${el.naturalWidth}x${el.naturalHeight}`,
            renderedSize: `${Math.round(rect.width)}x${Math.round(rect.height)}`,
            objectFit: fit,
            driftPercent: Math.round(ratioDrift * 100),
          });
        } else if (
          rect.width >= 80 &&
          rect.width * dpr > el.naturalWidth * 1.6 &&
          mediaIssues.length < LIMITS.samples
        ) {
          mediaIssues.push({
            type: 'upscaled-low-res-image',
            selector: shortSelector(el),
            naturalWidth: el.naturalWidth,
            requiredPhysicalWidth: Math.round(rect.width * dpr),
          });
        }
      }
      continue;
    }

    if (tag === 'hr') {
      horizontalDividerCount += 1;
    } else if (!['td', 'th', 'tr', 'thead', 'tbody'].includes(tag) && rect.width > window.innerWidth * 0.25) {
      const bt = parseFloat(st.borderTopWidth) || 0;
      const bb = parseFloat(st.borderBottomWidth) || 0;
      const bl = parseFloat(st.borderLeftWidth) || 0;
      const brw = parseFloat(st.borderRightWidth) || 0;
      if (((bt > 0 && bb === 0) || (bb > 0 && bt === 0)) && bl === 0 && brw === 0) {
        horizontalDividerCount += 1;
      }
    }

    const br = st.borderRadius;
    if (br && br !== '0px') {
      radiusCounts.set(br, (radiusCounts.get(br) || 0) + 1);
    }

    const innerR = parseFloat(st.borderTopLeftRadius);
    if (
      Number.isFinite(innerR) &&
      innerR > 0 &&
      innerR < 200 &&
      el.parentElement &&
      nestedRadiusIssues.length < LIMITS.samples
    ) {
      const pst = getComputedStyle(el.parentElement);
      const outerR = parseFloat(pst.borderTopLeftRadius);
      const pad = Math.min(parseFloat(pst.paddingTop) || 0, parseFloat(pst.paddingLeft) || 0);
      const innerBg = parseCssColor(st.backgroundColor);
      const innerHasBoundary = (innerBg && innerBg.a > 0.1) || (parseFloat(st.borderTopWidth) || 0) > 0;
      if (
        innerHasBoundary &&
        Number.isFinite(outerR) &&
        outerR >= 8 &&
        outerR < 200 &&
        pad >= 6 &&
        pad <= 40
      ) {
        const expectedR = Math.max(4, outerR - pad);
        if (Math.abs(innerR - expectedR) >= 5 && innerR >= outerR) {
          nestedRadiusIssues.push({
            parentSelector: shortSelector(el.parentElement),
            childSelector: shortSelector(el),
            outerRadiusPx: Math.round(outerR),
            paddingPx: Math.round(pad),
            innerRadiusPx: Math.round(innerR),
            expectedInnerRadiusPx: Math.round(expectedR),
          });
        }
      }
    }

    for (const prop of ['paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft', 'gap']) {
      const val = parseFloat(st[prop]);
      if (val > 0 && val <= 96 && Math.abs(val % 4) > 0.5 && Math.abs(val - 1) > 0.1 && Math.abs(val - 2) > 0.1) {
        const key = `${prop}:${Math.round(val)}px`;
        spacingOffGrid.set(key, (spacingOffGrid.get(key) || 0) + 1);
      }
    }

    if (!hasDirectText(el)) continue;
    const text = el.textContent.trim().replace(/\s+/g, ' ').slice(0, 48);
    if (!text) continue;

    const fs = parseFloat(st.fontSize);
    const fsKey = `${Math.round(fs * 10) / 10}px`;
    fontSizeCounts.set(fsKey, (fontSizeCounts.get(fsKey) || 0) + 1);
    const ff = st.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '');
    fontFamilyCounts.set(ff, (fontFamilyCounts.get(ff) || 0) + 1);

    if (fs < 12 && smallTextSamples.length < LIMITS.samples) {
      smallTextSamples.push({
        selector: shortSelector(el),
        text,
        fontSize: fsKey,
        isAuxiliaryZone: isFooterOrAuxiliaryZone(el),
      });
    }

    const lh = parseFloat(st.lineHeight);
    const overflowY = st.overflowY || st.overflow;
    if (
      Number.isFinite(lh) &&
      fs > 0 &&
      lh / fs < 1.2 &&
      (overflowY === 'hidden' || overflowY === 'clip') &&
      /[gypqj]/i.test(text) &&
      clippedDescenderRisks.length < LIMITS.samples
    ) {
      clippedDescenderRisks.push({
        selector: shortSelector(el),
        text,
        fontSize: fsKey,
        lineHeight: `${Math.round(lh * 10) / 10}px`,
        ratio: Math.round((lh / fs) * 100) / 100,
      });
    }

    if (tag === 'code' && !el.closest('pre') && el.parentElement && inlineCodeSizeMismatch.length < LIMITS.samples) {
      const parentFs = parseFloat(getComputedStyle(el.parentElement).fontSize);
      if (Number.isFinite(parentFs) && fs >= parentFs - 0.5) {
        inlineCodeSizeMismatch.push({
          selector: shortSelector(el),
          text,
          codeFontSize: fsKey,
          parentFontSize: `${Math.round(parentFs * 10) / 10}px`,
        });
      }
    }

    if (
      tag === 'p' &&
      window.innerWidth >= 900 &&
      el.textContent.trim().length >= 45 &&
      wideMeasureParagraphs.length < LIMITS.samples
    ) {
      const approxLine = Number.isFinite(lh) ? lh : fs * 1.4;
      if (rect.width > 760 && rect.height > approxLine * 1.5) {
        wideMeasureParagraphs.push({
          selector: shortSelector(el),
          text,
          widthPx: Math.round(rect.width),
          fontSize: fsKey,
          lineHeight: st.lineHeight,
        });
      }
    }

    if (el.matches(':disabled') || el.getAttribute('aria-disabled') === 'true') continue;

    const fgRaw = parseCssColor(st.color);
    if (!fgRaw) continue;
    const effOp = resolveSubtreeOpacity(el);
    const bgInfo = resolveBackdrop(el, true);

    if (bgInfo.hasImageUrlBg && textOverImageRisks.length < LIMITS.samples) {
      textOverImageRisks.push({
        selector: shortSelector(el),
        text,
        fg: toHex(fgRaw),
      });
    }

    // 在所有候选背景表面（含渐变最亮与最暗端）上取最差对比度
    let worstRatio = Infinity;
    let worstBg = bgInfo.primaryColor;
    let worstFg = fgRaw;
    for (const surf of bgInfo.candidateSurfaces) {
      const compFg = composite({ r: fgRaw.r, g: fgRaw.g, b: fgRaw.b, a: fgRaw.a * effOp }, surf);
      const r = contrastRatio(compFg, surf);
      if (r < worstRatio) {
        worstRatio = r;
        worstBg = surf;
        worstFg = compFg;
      }
    }

    const large = isLargeText(fs, st.fontWeight);
    const threshold = large ? 3.0 : 4.5;

    if (worstRatio < threshold && contrastIssues.length < LIMITS.contrast) {
      const dedupeKey = `${shortSelector(el)}|${toHex(worstFg)}|${toHex(worstBg)}|${fsKey}`;
      if (!seenContrastKeys.has(dedupeKey)) {
        seenContrastKeys.add(dedupeKey);
        const auxiliary = isFooterOrAuxiliaryZone(el);
        const marginal = !large && worstRatio >= 3.5;
        contrastIssues.push({
          selector: shortSelector(el),
          text,
          fontSize: fsKey,
          fontWeight: st.fontWeight,
          isLargeText: large,
          threshold,
          fg: toHex(worstFg),
          bg: toHex(worstBg),
          ratio: Math.round(worstRatio * 100) / 100,
          apcaLc: apcaContrastLc(worstFg, worstBg),
          fromGradient: bgInfo.candidateSurfaces.length > 1,
          needsImagePixelSample: bgInfo.hasImageUrlBg,
          isAuxiliaryZone: auxiliary,
          suggestedSeverity: worstRatio < 3.0 && !auxiliary ? 'P0' : auxiliary && marginal ? 'P2' : marginal ? 'P1' : 'P0',
          aboveTheFold: rect.top >= 0 && rect.top < window.innerHeight,
        });
      }
    }
  }

  // 计算宏观主对齐轴线（Primary Alignment Rails）并识别 3..14px 的近似错位（Near-Miss）
  const primaryRails = Array.from(alignmentBuckets.entries())
    .filter(([, count]) => count >= 2)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([leftPx, count]) => ({ leftPx, count }));

  const nearMissAlignments = [];
  if (primaryRails.length > 0) {
    const isOnAnyRail = (x) => x !== null && primaryRails.some((r) => Math.abs(x - r.leftPx) <= 2);
    for (const item of alignmentElements) {
      // 若子元素左缘完全由一个已对齐在主轴线上的父容器正常 padding+border 缩进产生，属于合法嵌套而非错边
      if (
        item.expectedFromParentPaddingPx !== null &&
        Math.abs(item.leftPx - item.expectedFromParentPaddingPx) <= 1 &&
        isOnAnyRail(item.parentBoxLeftPx)
      ) {
        continue;
      }
      let minDiff = Infinity;
      let nearestRail = primaryRails[0].leftPx;
      for (const rail of primaryRails) {
        const diff = Math.abs(item.leftPx - rail.leftPx);
        if (diff < minDiff) {
          minDiff = diff;
          nearestRail = rail.leftPx;
        }
      }
      if (minDiff >= 3 && minDiff <= 14 && nearMissAlignments.length < LIMITS.samples) {
        nearMissAlignments.push({
          selector: item.selector,
          elementLeftPx: item.leftPx,
          nearestRailLeftPx: nearestRail,
          offsetPx: item.leftPx - nearestRail,
        });
      }
    }
  }

  const headingElements = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6')).filter((el) =>
    isPerceivable(el, getComputedStyle(el), el.getBoundingClientRect())
  );
  const headingSpacingIssues = [];
  const headings = headingElements.map((el) => {
    const st = getComputedStyle(el);
    const mt = parseFloat(st.marginTop) || 0;
    const mb = parseFloat(st.marginBottom) || 0;
    const level = parseInt(el.tagName[1], 10);
    const text = el.textContent.trim().replace(/\s+/g, ' ').slice(0, 50);
    if (
      level >= 2 &&
      el.previousElementSibling &&
      el.nextElementSibling &&
      mb > 0 &&
      mt > 0 &&
      mt < mb &&
      headingSpacingIssues.length < LIMITS.samples
    ) {
      headingSpacingIssues.push({
        selector: shortSelector(el),
        text,
        marginTopPx: Math.round(mt),
        marginBottomPx: Math.round(mb),
      });
    }
    return {
      level,
      text,
      fontSize: st.fontSize,
      lineHeight: st.lineHeight,
      letterSpacing: st.letterSpacing,
      marginTop: st.marginTop,
      marginBottom: st.marginBottom,
    };
  });

  const headingSkips = [];
  for (let i = 1; i < headings.length; i++) {
    if (headings[i].level - headings[i - 1].level > 1) {
      headingSkips.push(`H${headings[i - 1].level} -> H${headings[i].level} (${headings[i].text})`);
    }
  }

  const interactiveSelector =
    'a[href], button, input:not([type="hidden"]), select, textarea, [role="button"], [role="switch"], [role="checkbox"], [tabindex]:not([tabindex="-1"])';
  const touchTargetIssues = [];
  const ctaCandidates = [];
  const a11yIssues = [];
  const boundaryCheckTags = new Set(['input', 'select', 'textarea']);

  for (const el of Array.from(document.querySelectorAll(interactiveSelector))) {
    const st = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    if (!isPerceivable(el, st, rect)) continue;
    if (el.matches(':disabled') || el.getAttribute('aria-disabled') === 'true') continue;

    const tag = el.tagName.toLowerCase();
    const role = (el.getAttribute('role') || '').toLowerCase();
    const w = Math.round(rect.width);
    const h = Math.round(rect.height);
    const label = (
      el.getAttribute('aria-label') ||
      el.textContent ||
      el.getAttribute('title') ||
      el.getAttribute('placeholder') ||
      ''
    )
      .trim()
      .replace(/\s+/g, ' ')
      .slice(0, 40);

    // Z-index 悬浮遮挡碰撞实测（视口内可交互控件中心点命中测试）
    if (
      rect.top >= 4 &&
      rect.bottom <= window.innerHeight - 4 &&
      rect.left >= 4 &&
      rect.right <= window.innerWidth - 4 &&
      w >= 16 &&
      h >= 16 &&
      occlusionIssues.length < LIMITS.samples
    ) {
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const topHit = document.elementFromPoint(cx, cy);
      if (topHit && topHit !== el && !el.contains(topHit) && !topHit.contains(el)) {
        const sharedLabel = el.closest('label');
        if (!sharedLabel || !sharedLabel.contains(topHit)) {
          occlusionIssues.push({
            targetSelector: shortSelector(el),
            targetLabel: label || '(unnamed)',
            occludedBySelector: shortSelector(topHit),
            point: `${Math.round(cx)},${Math.round(cy)}`,
          });
        }
      }
    }

    const isInlineLink = tag === 'a' && st.display === 'inline';
    const minTarget = meta.isMobileViewport ? 44 : 24;
    if (!isInlineLink && (w < 24 || h < 24 || (meta.isMobileViewport && (w < 44 || h < 44)))) {
      if (touchTargetIssues.length < LIMITS.targets) {
        touchTargetIssues.push({
          selector: shortSelector(el),
          label: label || '(unnamed)',
          width: w,
          height: h,
          belowHardFloor24: w < 24 || h < 24,
          isAuxiliaryZone: isFooterOrAuxiliaryZone(el),
          recommendedMin: minTarget,
        });
      }
    }

    if (
      (boundaryCheckTags.has(tag) || role === 'switch' || role === 'checkbox') &&
      nonTextContrastIssues.length < LIMITS.nonTextContrast
    ) {
      const outerBg = resolveBackdrop(el, false).primaryColor;
      const selfSurface = resolveBackdrop(el, true).primaryColor;
      const fillRatio = contrastRatio(selfSurface, outerBg);
      const bw = Math.max(
        parseFloat(st.borderTopWidth) || 0,
        parseFloat(st.borderBottomWidth) || 0
      );
      let borderRatio = 1;
      let borderHex = 'none';
      if (bw >= 0.5) {
        const bc = parseCssColor(st.borderTopColor || st.borderBottomColor);
        if (bc && bc.a > 0) {
          const effBorder = composite({ r: bc.r, g: bc.g, b: bc.b, a: bc.a * resolveSubtreeOpacity(el) }, outerBg);
          borderRatio = contrastRatio(effBorder, outerBg);
          borderHex = toHex(effBorder);
        }
      }
      const bestBoundaryRatio = Math.max(fillRatio, borderRatio);
      if (bestBoundaryRatio < 3.0) {
        nonTextContrastIssues.push({
          selector: shortSelector(el),
          outerBg: toHex(outerBg),
          fillHex: toHex(selfSurface),
          borderHex,
          bestRatio: Math.round(bestBoundaryRatio * 100) / 100,
          threshold: 3.0,
        });
      }
    }

    if ((tag === 'button' || tag === 'a') && !label) {
      const imgWithAlt = el.querySelector('img[alt]:not([alt=""])');
      if (!imgWithAlt && a11yIssues.length < LIMITS.a11y) {
        a11yIssues.push({ type: 'missing-accessible-name', selector: shortSelector(el) });
      }
    }

    if (boundaryCheckTags.has(tag)) {
      const type = (el.getAttribute('type') || '').toLowerCase();
      if (!['submit', 'button', 'reset', 'checkbox', 'radio'].includes(type)) {
        const hasLabel = Boolean(
          el.getAttribute('aria-label') ||
            el.getAttribute('aria-labelledby') ||
            el.closest('label') ||
            (el.id && document.querySelector(`label[for="${CSS.escape(el.id)}"]`))
        );
        if (!hasLabel && a11yIssues.length < LIMITS.a11y) {
          a11yIssues.push({
            type: 'input-missing-label',
            selector: shortSelector(el),
            placeholder: el.getAttribute('placeholder') || '',
          });
        }
        const fs = parseFloat(st.fontSize);
        if (meta.isMobileViewport && fs < 16 && a11yIssues.length < LIMITS.a11y) {
          a11yIssues.push({
            type: 'mobile-input-font-below-16px',
            selector: shortSelector(el),
            fontSize: `${fs}px`,
          });
        }
      }
    }

    if (
      rect.top >= 0 &&
      rect.top < window.innerHeight &&
      h >= 32 &&
      w >= 60 &&
      (tag === 'button' || tag === 'a')
    ) {
      const bgInfo = resolveBackdrop(el, true);
      const bg = parseCssColor(st.backgroundColor);
      const hasGradientFill = st.backgroundImage && st.backgroundImage.includes('gradient(');
      const hasFill = Boolean((bg && bg.a > 0.2) || hasGradientFill);
      const borderColor = parseCssColor(st.borderTopColor);
      const hasBorder = (parseFloat(st.borderTopWidth) || 0) > 0 && Boolean(borderColor && borderColor.a > 0.2);
      if (hasFill || hasBorder) {
        const textParsed = parseCssColor(st.color) || { r: 0, g: 0, b: 0, a: 1 };
        ctaCandidates.push({
          selector: shortSelector(el),
          label: label || '(unnamed)',
          size: `${w}x${h}`,
          top: Math.round(rect.top),
          bg: hasFill ? toHex(bgInfo.primaryColor) : 'none',
          color: toHex(textParsed),
          borderRadius: st.borderRadius,
          hasFill,
        });
      }
    }
  }

  let missingAltCount = 0;
  for (const img of Array.from(document.querySelectorAll('img'))) {
    const st = getComputedStyle(img);
    if (isPerceivable(img, st, img.getBoundingClientRect()) && !img.hasAttribute('alt')) {
      missingAltCount += 1;
    }
  }

  const sortMap = (m, limit) =>
    Array.from(m.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, limit)
      .map(([value, count]) => ({ value, count }));

  const approxScreens = Math.max(1, meta.scrollHeight / viewportHeight);

  return {
    meta,
    bodyDefaults: {
      fontFamily: bodyStyle.fontFamily,
      fontSize: bodyStyle.fontSize,
      lineHeight: bodyStyle.lineHeight,
      color: bodyStyle.color,
      backgroundColor: bodyStyle.backgroundColor,
    },
    typography: {
      distinctFontSizeCount: fontSizeCounts.size,
      fontSizes: sortMap(fontSizeCounts, 15),
      fontFamilies: sortMap(fontFamilyCounts, 10),
      smallTextUnder12px: smallTextSamples,
      clippedDescenderRisks,
      inlineCodeSizeMismatch,
      wideMeasureParagraphs,
      h1Count: headings.filter((h) => h.level === 1).length,
      headings: headings.slice(0, 20),
      headingSkips,
      headingSpacingIssues,
    },
    ctaCandidatesAboveFold: ctaCandidates.slice(0, 12),
    contrastIssues,
    textOverImageRisks,
    nonTextContrastIssues,
    touchTargetIssues,
    occlusionIssues,
    mediaIssues,
    a11ySummary: {
      missingAltImgCount: missingAltCount,
      issues: a11yIssues,
    },
    structureAndTokens: {
      primaryAlignmentRails: primaryRails,
      nearMissAlignments,
      horizontalDividerCount,
      dividersPerScreen: Math.round((horizontalDividerCount / approxScreens) * 10) / 10,
      nestedRadiusIssues,
      topBorderRadii: sortMap(radiusCounts, 10),
      off4pxGridSpacingSamples: sortMap(spacingOffGrid, 12),
    },
  };
})();
