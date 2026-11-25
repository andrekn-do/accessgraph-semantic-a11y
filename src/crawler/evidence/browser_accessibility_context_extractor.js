// Neutral browser-side semantic/accessibility evidence extraction only.
async ({ stateId, stateContext, screenshotPath, limits, schemaVersion, fragmentResolutionSchemaVersion }) => {
  const maxTextLength = limits.max_text_length;
  const textOf = (value, max = maxTextLength) => {
    const normalized = String(value || '').replace(/\s+/g, ' ').trim();
    return normalized.slice(0, max);
  };
  const maybeText = (value, max = maxTextLength) => {
    const normalized = textOf(value, max);
    return normalized || null;
  };
  const attr = (el, name) => el.getAttribute(name);
  const attrText = (el, name) => maybeText(attr(el, name));
  const roleOf = (el) => attr(el, 'role') || '';
  const tagOf = (el) => (el.tagName || '').toLowerCase();
  const cssEscape = (value) => {
    if (window.CSS && CSS.escape) return CSS.escape(String(value));
    return String(value).replace(/[^a-zA-Z0-9_-]/g, '\\$&');
  };
  const stableHash = (value) => {
    let hash = 2166136261;
    const input = String(value || '');
    for (let index = 0; index < input.length; index += 1) {
      hash ^= input.charCodeAt(index);
      hash = Math.imul(hash, 16777619);
    }
    return (hash >>> 0).toString(16).padStart(8, '0');
  };
  const isHiddenByStyle = (el) => {
    const style = window.getComputedStyle(el);
    return style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0;
  };
  const isVisible = (el) => {
    const rect = el.getBoundingClientRect();
    return !!(rect.width || rect.height)
      && !el.hidden
      && attr(el, 'aria-hidden') !== 'true'
      && !isHiddenByStyle(el);
  };
  const boundingBox = (el) => {
    const rect = el.getBoundingClientRect();
    return {
      x: Number(rect.x.toFixed(2)),
      y: Number(rect.y.toFixed(2)),
      width: Number(rect.width.toFixed(2)),
      height: Number(rect.height.toFixed(2))
    };
  };
  const computedStyle = (el) => {
    const style = window.getComputedStyle(el);
    return {
      display: style.display || '',
      visibility: style.visibility || '',
      color: style.color || '',
      background_color: style.backgroundColor || '',
      font_size: style.fontSize || '',
      font_weight: style.fontWeight || ''
    };
  };
  const xpathOf = (el) => {
    if (!el || el.nodeType !== Node.ELEMENT_NODE) return '';
    const parts = [];
    let current = el;
    while (current && current.nodeType === Node.ELEMENT_NODE) {
      const tag = tagOf(current);
      let index = 1;
      let previous = current.previousElementSibling;
      while (previous) {
        if (tagOf(previous) === tag) index += 1;
        previous = previous.previousElementSibling;
      }
      parts.unshift(`${tag}[${index}]`);
      current = current.parentElement;
    }
    return `/${parts.join('/')}`;
  };
  const selectorOf = (el) => {
    const tag = tagOf(el);
    if (el.id) return `${tag}#${cssEscape(el.id)}`;
    const role = roleOf(el);
    const name = attr(el, 'name');
    if (role) return `${tag}[role="${role.replace(/"/g, '\\"')}"]`;
    if (name) return `${tag}[name="${String(name).replace(/"/g, '\\"')}"]`;
    const parent = el.parentElement;
    if (!parent) return tag;
    const sameTag = Array.from(parent.children).filter((child) => tagOf(child) === tag);
    const index = sameTag.indexOf(el);
    return index >= 0 ? `${tag}:nth-of-type(${index + 1})` : tag;
  };
  const elementsFromIds = (rawIds) => String(rawIds || '')
    .split(/\s+/)
    .filter(Boolean)
    .map((id) => document.getElementById(id))
    .filter(Boolean);
  const inputTypeOf = (el) => String(attr(el, 'type') || '').toLowerCase();
  const buttonLikeInputTypes = new Set(['button', 'submit', 'reset', 'image']);
  const isValueBearingFormControl = (el) => {
    const tag = tagOf(el);
    if (tag === 'textarea' || tag === 'select') return true;
    if (tag === 'input') return !buttonLikeInputTypes.has(inputTypeOf(el));
    return roleOf(el) === 'textbox' || roleOf(el) === 'combobox';
  };
  const scrubValueBearingFields = (root) => {
    const scrub = (node) => {
      if (!node || node.nodeType !== Node.ELEMENT_NODE) return;
      const nodeTag = tagOf(node);
      if (nodeTag === 'input') {
        node.removeAttribute('value');
      } else if (nodeTag === 'textarea') {
        node.removeAttribute('value');
        node.textContent = '';
      } else if (nodeTag === 'option') {
        node.removeAttribute('value');
      }
    };
    scrub(root);
    for (const node of Array.from(root.querySelectorAll('input, textarea, option'))) {
      scrub(node);
    }
  };
  const safeRawHtml = (el) => {
    const clone = el.cloneNode(true);
    scrubValueBearingFields(clone);
    return textOf(clone.outerHTML || '');
  };
  const safeNodeText = (el) => {
    const clone = el.cloneNode(true);
    scrubValueBearingFields(clone);
    return textOf(clone.innerText || clone.textContent || '');
  };
  const labelTextSegments = (label) => {
    const segments = [];
    for (const node of Array.from(label.childNodes)) {
      let segment = '';
      if (node.nodeType === Node.TEXT_NODE) {
        segment = textOf(node.textContent || '');
      } else if (node.nodeType === Node.ELEMENT_NODE) {
        segment = safeNodeText(node);
      }
      if (segment) segments.push(segment);
    }
    return segments;
  };
  const visibleContextText = (el) => {
    if (!el) return '';
    const clone = el.cloneNode(true);
    const sourceNodes = Array.from(el.querySelectorAll('*'));
    const cloneNodes = Array.from(clone.querySelectorAll('*'));
    for (let index = sourceNodes.length - 1; index >= 0; index -= 1) {
      const sourceNode = sourceNodes[index];
      const cloneNode = cloneNodes[index];
      if (
        ['script', 'style', 'noscript'].includes(tagOf(sourceNode))
        || sourceNode.hidden
        || attr(sourceNode, 'aria-hidden') === 'true'
        || isHiddenByStyle(sourceNode)
      ) {
        cloneNode.remove();
      }
    }
    scrubValueBearingFields(clone);
    return textOf(clone.innerText || clone.textContent || '');
  };
  const labelledByText = (el) => elementsFromIds(attr(el, 'aria-labelledby'))
    .map((node) => safeNodeText(node))
    .filter(Boolean)
    .join(' ');
  const describedByText = (el) => elementsFromIds(attr(el, 'aria-describedby'))
    .map((node) => safeNodeText(node))
    .filter(Boolean)
    .join(' ');
  const explicitLabelsFor = (el) => {
    const id = attr(el, 'id');
    return id ? Array.from(document.querySelectorAll(`label[for="${cssEscape(id)}"]`)) : [];
  };
  const explicitLabelText = (el) => {
    return explicitLabelsFor(el)
      .map((label) => safeNodeText(label))
      .filter(Boolean)
      .join(' ');
  };
  const wrappingLabelFor = (el) => el.closest('label');
  const wrappingLabelText = (el) => {
    const label = wrappingLabelFor(el);
    return label ? safeNodeText(label) : '';
  };
  const ownText = (el, options = {}) => {
    if (!options.includeControlValue && isValueBearingFormControl(el)) {
      return textOf(attr(el, 'alt') || attr(el, 'title') || '');
    }
    return textOf(el.innerText || el.textContent || el.value || attr(el, 'alt') || '');
  };
  const approximateAccessibleName = (el, options = {}) => {
    return textOf(
      attr(el, 'aria-label')
      || labelledByText(el)
      || explicitLabelText(el)
      || wrappingLabelText(el)
      || attr(el, 'alt')
      || attr(el, 'title')
      || ownText(el, options)
    );
  };
  const elementIdFor = (el, kind = '') => {
    const seed = [
      stateId,
      xpathOf(el),
      tagOf(el),
      roleOf(el),
      approximateAccessibleName(el) || ownText(el)
    ].join('|');
    return `e_${stableHash(seed)}`;
  };
  const landmarkSelector = 'header, nav, main, aside, footer, section, form, search, [role="banner"], [role="navigation"], [role="main"], [role="complementary"], [role="contentinfo"], [role="region"], [role="form"], [role="search"]';
  const headingSelector = 'h1, h2, h3, h4, h5, h6';
  const headingScopeSchemaVersion = 'heading_scope_v1';
  const headingScopeStrategy = 'within_nearest_scope_root_until_next_same_or_higher_heading';
  const headingScopeItemLimit = 8;
  const headingScopeItemTextLength = 160;
  const headingScopeRootSelector = 'dialog, [role="dialog"], section, article, main, aside, nav, form, li';
  const headingScopeTraversalSelector = [
    headingSelector,
    'p',
    'li',
    'button',
    'input:not([type="hidden"])',
    'textarea',
    'select',
    '[role="button"]',
    'a[href]',
    '[role="link"]',
    'label',
    'legend',
    'figcaption',
    'blockquote',
    'article',
    '[role="article"]',
    'summary'
  ].join(',');
  const headingScopeCountKeys = {
    paragraph: 'paragraphs',
    list_item: 'list_items',
    button: 'buttons',
    link: 'links',
    form_control: 'form_controls',
    label: 'labels',
    legend: 'legends',
    figcaption: 'figcaptions',
    blockquote: 'blockquotes',
    card: 'cards',
    other_text_block: 'other_text_blocks'
  };
  const nearestLandmark = (el) => {
    const landmark = el.closest(landmarkSelector);
    if (!landmark || landmark === el) return {};
    return {
      element_id: elementIdFor(landmark, 'landmark'),
      tag: tagOf(landmark),
      role: roleOf(landmark),
      accessible_name: maybeText(approximateAccessibleName(landmark)),
      selector: selectorOf(landmark)
    };
  };
  const nearestHeading = (el) => {
    const nearest = nearestHeadingElement(el);
    if (!nearest || nearest === el) return {};
    return {
      element_id: elementIdFor(nearest, 'heading'),
      tag: tagOf(nearest),
      text: textOf(nearest.innerText || nearest.textContent),
      selector: selectorOf(nearest)
    };
  };
  const ancestorRoles = (el) => {
    const roles = [];
    let current = el.parentElement;
    while (current) {
      const role = roleOf(current);
      if (role) roles.push(role);
      current = current.parentElement;
    }
    return roles;
  };
  function nearestHeadingElement(el) {
    const headings = Array.from(document.querySelectorAll(headingSelector))
      .filter((heading) => isVisible(heading));
    let nearest = null;
    for (const heading of headings) {
      const position = heading.compareDocumentPosition(el);
      if (position & Node.DOCUMENT_POSITION_FOLLOWING) nearest = heading;
    }
    return nearest;
  }
  const sectionHeading = (el) => {
    const section = el.closest('section, article, main, aside, nav, header, footer, form');
    const heading = section ? section.querySelector(headingSelector) : null;
    if (heading) return textOf(heading.innerText || heading.textContent);
    const nearest = nearestHeading(el);
    return nearest && nearest.text ? nearest.text : '';
  };
  const nearbyText = (el) => [
    el.previousElementSibling && isVisible(el.previousElementSibling) ? visibleContextText(el.previousElementSibling) : '',
    el.nextElementSibling && isVisible(el.nextElementSibling) ? visibleContextText(el.nextElementSibling) : ''
  ].map((value) => textOf(value, 250)).filter(Boolean).join(' ');
  const headingLevelOf = (el) => Number((el.tagName || 'H0').slice(1)) || null;
  const isHeadingElement = (el) => !!(el && el.matches && el.matches(headingSelector));
  const headingScopeCounts = () => ({
    paragraphs: 0,
    list_items: 0,
    buttons: 0,
    links: 0,
    form_controls: 0,
    labels: 0,
    legends: 0,
    figcaptions: 0,
    blockquotes: 0,
    cards: 0,
    other_text_blocks: 0,
    sampled_items: 0,
    omitted_items: 0
  });
  const isVisibleInHeadingScope = (el, root) => {
    if (!isVisible(el)) return false;
    let current = el.parentElement;
    while (current && current !== root.parentElement) {
      if (current.hidden || attr(current, 'aria-hidden') === 'true' || isHiddenByStyle(current)) {
        return false;
      }
      if (current === root) break;
      current = current.parentElement;
    }
    return true;
  };
  const headingScopeRootFor = (heading) => heading.closest(headingScopeRootSelector)
    || document.body
    || document.documentElement;
  const headingScopeKindFor = (el) => {
    const tag = tagOf(el);
    const role = roleOf(el);
    if (tag === 'p') return 'paragraph';
    if (tag === 'button' || role === 'button' || (tag === 'input' && buttonLikeInputTypes.has(inputTypeOf(el)))) return 'button';
    if (tag === 'a' || role === 'link') return 'link';
    if (tag === 'input' || tag === 'textarea' || tag === 'select' || role === 'textbox' || role === 'combobox' || role === 'checkbox' || role === 'radio' || role === 'switch' || role === 'slider') return 'form_control';
    if (tag === 'label') return 'label';
    if (tag === 'legend') return 'legend';
    if (tag === 'figcaption') return 'figcaption';
    if (tag === 'blockquote') return 'blockquote';
    if (tag === 'li') return 'list_item';
    if ((tag === 'article' || role === 'article') && !el.querySelector('p, li, button, a[href], input, textarea, select, label, legend, figcaption, blockquote')) {
      return 'card';
    }
    if (tag === 'summary') return 'other_text_block';
    return null;
  };
  const headingScopeTextFor = (el, kind) => {
    if (kind === 'form_control') {
      return textOf(
        [
          approximateAccessibleName(el),
          attr(el, 'placeholder'),
          attr(el, 'type'),
          attr(el, 'autocomplete')
        ].filter(Boolean).join(' '),
        headingScopeItemTextLength
      );
    }
    return textOf(
      approximateAccessibleName(el, { includeControlValue: kind === 'button' })
      || visibleContextText(el),
      headingScopeItemTextLength
    );
  };
  const headingScopeItemFor = (el, kind) => {
    const text = headingScopeTextFor(el, kind);
    if (!text) return null;
    return {
      kind,
      element_id: elementIdFor(el, kind),
      tag: tagOf(el),
      role: roleOf(el) || null,
      selector: selectorOf(el),
      text
    };
  };
  const headingScopeFor = (heading) => {
    const root = headingScopeRootFor(heading);
    const currentLevel = headingLevelOf(heading);
    const counts = headingScopeCounts();
    const sampledItems = [];
    const excerptParts = [];
    let seenHeading = false;
    const elements = Array.from(root.querySelectorAll(headingScopeTraversalSelector));

    for (const el of elements) {
      if (el === heading) {
        seenHeading = true;
        continue;
      }
      if (!seenHeading || !isVisibleInHeadingScope(el, root)) {
        continue;
      }
      if (isHeadingElement(el)) {
        const nextLevel = headingLevelOf(el);
        if (currentLevel && nextLevel && nextLevel <= currentLevel) {
          break;
        }
        continue;
      }
      const kind = headingScopeKindFor(el);
      if (!kind) continue;
      const item = headingScopeItemFor(el, kind);
      if (!item) continue;
      const countKey = headingScopeCountKeys[kind];
      if (countKey) counts[countKey] += 1;
      if (sampledItems.length < headingScopeItemLimit) {
        sampledItems.push(item);
        excerptParts.push(item.text);
      } else {
        counts.omitted_items += 1;
      }
    }

    counts.sampled_items = sampledItems.length;
    const fullExcerpt = excerptParts.join(' ');
    const textExcerpt = textOf(fullExcerpt);
    return {
      schema_version: headingScopeSchemaVersion,
      strategy: headingScopeStrategy,
      text_excerpt: textExcerpt,
      truncated: counts.omitted_items > 0 || fullExcerpt.length > textExcerpt.length,
      content_counts: counts,
      sampled_items: sampledItems
    };
  };
  const formSummary = (form) => form ? {
    element_id: elementIdFor(form, 'form'),
    selector: selectorOf(form),
    accessible_name: maybeText(approximateAccessibleName(form))
  } : null;
  const baseElement = (el, kind, options = {}) => {
    const parent = el.parentElement;
    const text = ownText(el, { includeControlValue: options.includeControlValue === true });
    return {
      element_id: elementIdFor(el, kind),
      kind,
      tag: tagOf(el),
      role: roleOf(el) || null,
      selector: selectorOf(el),
      xpath: xpathOf(el),
      text,
      accessible_name: maybeText(approximateAccessibleName(el, { includeControlValue: options.includeControlValue === true })),
      aria_label: attrText(el, 'aria-label'),
      aria_labelledby: attrText(el, 'aria-labelledby'),
      aria_describedby: attrText(el, 'aria-describedby'),
      title: attrText(el, 'title'),
      visible: isVisible(el),
      bounding_box: boundingBox(el),
      computed_style: computedStyle(el),
      structure: {
        parent_tag: parent ? tagOf(parent) : null,
        parent_role: parent ? (roleOf(parent) || null) : null,
        nearest_landmark: nearestLandmark(el),
        nearest_heading: nearestHeading(el),
        ancestor_roles: ancestorRoles(el),
        parent_form: el.closest('form') && el.closest('form') !== el ? formSummary(el.closest('form')) : null
      },
      context: {
        nearby_text: textOf(nearbyText(el)),
        parent_text: textOf(visibleContextText(parent)),
        section_heading: textOf(sectionHeading(el))
      },
      raw_html: safeRawHtml(el)
    };
  };

  const truncation = {};
  const capped = (category, items, limitKey) => {
    const limit = limits[limitKey];
    if (!Number.isFinite(limit) || items.length <= limit) return items;
    truncation[category] = {
      limit,
      original_count: items.length,
      omitted_count: items.length - limit
    };
    return items.slice(0, limit);
  };
  const parseFragmentOnlyHref = (value) => {
    const rawHref = String(value || '');
    const href = rawHref.trim();
    if (!href.startsWith('#')) {
      return {
        raw_href: rawHref,
        fragment_id: null,
        status: 'unsupported',
        reason: 'not_fragment_only'
      };
    }
    if (href.length === 1) {
      return {
        raw_href: rawHref,
        fragment_id: null,
        status: 'unsupported',
        reason: 'empty_fragment'
      };
    }
    try {
      const fragmentId = decodeURIComponent(href.slice(1));
      if (!fragmentId) {
        return {
          raw_href: rawHref,
          fragment_id: null,
          status: 'unsupported',
          reason: 'empty_fragment'
        };
      }
      return {
        raw_href: rawHref,
        fragment_id: fragmentId,
        status: 'supported',
        reason: null
      };
    } catch (_error) {
      return {
        raw_href: rawHref,
        fragment_id: null,
        status: 'unsupported',
        reason: 'invalid_fragment_encoding'
      };
    }
  };
  const fragmentTargetIdentity = (el) => ({
    element_id: elementIdFor(el, 'fragment_target'),
    selector: selectorOf(el),
    xpath: xpathOf(el),
    tag: tagOf(el),
    role: roleOf(el) || null,
    id: attr(el, 'id') || '',
    visible: isVisible(el)
  });
  const fragmentResolutionIndex = (elements) => {
    const requestedIds = new Set(
      elements
        .map((el) => parseFragmentOnlyHref(attr(el, 'href')))
        .filter((parsed) => parsed.status === 'supported')
        .map((parsed) => parsed.fragment_id)
    );
    const matches = new Map(
      Array.from(requestedIds).map((fragmentId) => [
        fragmentId,
        { match_count: 0, unique_target: null }
      ])
    );
    if (!matches.size) return matches;

    for (const element of document.querySelectorAll('[id]')) {
      const id = attr(element, 'id') || '';
      const match = matches.get(id);
      if (!match) continue;
      match.match_count += 1;
      match.unique_target = match.match_count === 1 ? element : null;
    }
    return matches;
  };
  const fragmentResolutionFor = (el, resolutionIndex) => {
    const parsed = parseFragmentOnlyHref(attr(el, 'href'));
    if (parsed.status !== 'supported') {
      return {
        schema_version: fragmentResolutionSchemaVersion,
        status: 'unsupported',
        raw_href: parsed.raw_href,
        fragment_id: parsed.fragment_id,
        match_count: null,
        target: null,
        reason: parsed.reason
      };
    }
    const match = resolutionIndex.get(parsed.fragment_id) || {
      match_count: 0,
      unique_target: null
    };
    const status = match.match_count === 0
      ? 'missing'
      : match.match_count === 1
        ? 'unique'
        : 'ambiguous';
    return {
      schema_version: fragmentResolutionSchemaVersion,
      status,
      raw_href: parsed.raw_href,
      fragment_id: parsed.fragment_id,
      match_count: match.match_count,
      target: status === 'unique'
        ? fragmentTargetIdentity(match.unique_target)
        : null,
      reason: null
    };
  };
  const referencedById = new Map();
  const relationshipByKey = new Map();
  const addReferenced = (el, referenceType) => {
    if (!el) return null;
    const item = {
      ...baseElement(el, 'referenced'),
      reference_type: referenceType
    };
    if (tagOf(el) === 'label') {
      const textSegments = labelTextSegments(el);
      if (textSegments.length) item.text_segments = textSegments;
    }
    referencedById.set(item.element_id, item);
    return item;
  };
  const addRelationship = (type, fromEl, toEl, method) => {
    if (!fromEl || !toEl) return;
    const fromId = elementIdFor(fromEl, fromEl.matches('label') ? 'referenced' : '');
    const toId = elementIdFor(toEl, '');
    const key = `${type}|${fromId}|${toId}|${method}`;
    relationshipByKey.set(key, {
      type,
      from_element_id: fromId,
      to_element_id: toId,
      method
    });
  };
  const registerStructuralRelationshipsFor = (el, options = {}) => {
    const form = el.closest('form');
    if (options.formContains && form && form !== el) {
      addRelationship('form_contains', form, el, 'descendant');
    }
    const landmark = el.closest(landmarkSelector);
    if (options.landmarkContains !== false && landmark && landmark !== el) {
      addRelationship('landmark_contains', landmark, el, 'nearest');
    }
    const heading = nearestHeadingElement(el);
    if (options.headingContext && heading && heading !== el) {
      addRelationship('heading_context', heading, el, 'nearest_preceding');
    }
  };
  const registerReferencesFor = (el) => {
    for (const ref of elementsFromIds(attr(el, 'aria-labelledby'))) {
      addReferenced(ref, 'aria-labelledby');
      addRelationship('labelledby', ref, el, 'aria-labelledby');
    }
    for (const ref of elementsFromIds(attr(el, 'aria-describedby'))) {
      addReferenced(ref, 'aria-describedby');
      addRelationship('describes', ref, el, 'aria-describedby');
    }
    const explicitLabels = explicitLabelsFor(el);
    for (const explicitLabel of explicitLabels) {
      addReferenced(explicitLabel, 'label[for]');
      addRelationship('labels', explicitLabel, el, 'for');
    }
    const wrappingLabel = wrappingLabelFor(el);
    if (wrappingLabel && !explicitLabels.includes(wrappingLabel)) {
      addReferenced(wrappingLabel, 'label-wrapper');
      addRelationship('labels', wrappingLabel, el, 'wrapper');
    }
    for (const ref of elementsFromIds(attr(el, 'aria-controls'))) {
      addReferenced(ref, 'aria-controls');
      addRelationship('controls', el, ref, 'aria-controls');
    }
    for (const ref of elementsFromIds(attr(el, 'aria-owns'))) {
      addReferenced(ref, 'aria-owns');
      addRelationship('owns', el, ref, 'aria-owns');
    }
  };
  const visibleMatches = (selector) => Array.from(document.querySelectorAll(selector)).filter((el) => isVisible(el));

  const imageElements = visibleMatches('img, [role="img"]');
  const images = imageElements.map((el) => {
    registerStructuralRelationshipsFor(el, { headingContext: true });
    return {
      ...baseElement(el, 'image'),
      data_testid: attrText(el, 'data-testid'),
      src: el.currentSrc || attr(el, 'src') || '',
      alt: attrText(el, 'alt')
    };
  });

  const nearbyTranscriptText = (el) => {
    const transcriptSiblings = [
      el.nextElementSibling,
      el.parentElement ? Array.from(el.parentElement.children).find((child) => child !== el && /transcript/i.test(`${attr(child, 'aria-label') || ''} ${child.innerText || child.textContent || ''}`)) : null
    ].filter(Boolean);
    const match = transcriptSiblings.find((node) => /transcript/i.test(`${attr(node, 'aria-label') || ''} ${node.innerText || node.textContent || ''}`));
    return match ? maybeText(match.innerText || match.textContent) : null;
  };

  const textTrackReadyState = (track) => {
    const states = ['none', 'loading', 'loaded', 'error'];
    return states[track.readyState] || 'unknown';
  };
  const loadTextTrackEvidence = async (trackElements) => {
    const originalModes = new Map();
    for (const trackElement of trackElements) {
      const textTrack = trackElement.track;
      if (!textTrack) continue;
      originalModes.set(trackElement, textTrack.mode || 'disabled');
      if (textTrack.mode === 'disabled') textTrack.mode = 'hidden';
    }

    try {
      const timeoutMs = Number.isFinite(limits.max_media_track_wait_ms)
        ? Math.max(0, limits.max_media_track_wait_ms)
        : 0;
      const deadline = performance.now() + timeoutMs;
      while (
        trackElements.some((track) => track.readyState === 0 || track.readyState === 1)
        && performance.now() < deadline
      ) {
        await new Promise((resolve) => window.setTimeout(resolve, 50));
      }

      const evidence = new Map();
      const cueLimit = Number.isFinite(limits.max_media_cues_per_track)
        ? Math.max(0, limits.max_media_cues_per_track)
        : 0;
      for (const trackElement of trackElements) {
        const textTrack = trackElement.track;
        const originalMode = originalModes.get(trackElement) || (textTrack ? textTrack.mode : 'disabled');
        const rawCues = textTrack && textTrack.cues ? Array.from(textTrack.cues) : [];
        const readyState = textTrackReadyState(trackElement);
        const cueStatus = readyState === 'loaded'
          ? 'loaded'
          : readyState === 'error'
            ? 'error'
            : timeoutMs > 0
              ? 'timeout'
              : 'unavailable';
        evidence.set(trackElement, {
          element_id: elementIdFor(trackElement, 'media_track'),
          selector: selectorOf(trackElement),
          xpath: xpathOf(trackElement),
          kind: attr(trackElement, 'kind') || '',
          src: attr(trackElement, 'src') || '',
          current_src: trackElement.src || '',
          srclang: attr(trackElement, 'srclang') || '',
          label: attr(trackElement, 'label') || '',
          default: !!trackElement.default,
          mode: originalMode,
          ready_state: readyState,
          cue_status: cueStatus,
          cue_count: rawCues.length,
          cues_truncated: rawCues.length > cueLimit,
          cues: rawCues.slice(0, cueLimit).map((cue, index) => ({
            index,
            start_time: Number(cue.startTime),
            end_time: Number(cue.endTime),
            text: textOf(cue.text)
          }))
        });
      }
      return evidence;
    } finally {
      for (const [trackElement, originalMode] of originalModes.entries()) {
        if (trackElement.track) trackElement.track.mode = originalMode;
      }
    }
  };

  const videoElements = visibleMatches('video');
  const videoTrackElements = videoElements.flatMap((video) => Array.from(video.querySelectorAll('track')));
  const loadedTextTrackEvidence = await loadTextTrackEvidence(videoTrackElements);
  const videos = videoElements.map((el) => {
    registerStructuralRelationshipsFor(el, { headingContext: true });
    return {
      ...baseElement(el, 'video'),
      src: el.currentSrc || attr(el, 'src') || '',
      current_src: el.currentSrc || '',
      source_src: attr(el, 'src') || '',
      sources: Array.from(el.querySelectorAll('source')).map((source) => ({
        src: attr(source, 'src') || '',
        current_src: source.src || '',
        type: attr(source, 'type') || '',
        media: attr(source, 'media') || ''
      })),
      poster: attrText(el, 'poster'),
      controls: !!el.controls,
      preload: attr(el, 'preload') || '',
      autoplay: !!el.autoplay,
      muted: !!el.muted,
      loop: !!el.loop,
      duration: Number.isFinite(el.duration) ? Number(el.duration) : null,
      ready_state: Number(el.readyState),
      nearby_transcript_text: nearbyTranscriptText(el),
      tracks: Array.from(el.querySelectorAll('track'))
        .map((track) => loadedTextTrackEvidence.get(track))
        .filter(Boolean)
    };
  });

  const linkElements = visibleMatches('a[href], [role="link"]');
  const linkLimit = limits.max_links_per_state;
  const retainedLinkElements = Number.isFinite(linkLimit)
    ? linkElements.slice(0, Math.max(0, Math.floor(linkLimit)))
    : linkElements;
  const linkFragmentResolutions = fragmentResolutionIndex(retainedLinkElements);
  const links = linkElements.map((el) => {
    registerReferencesFor(el);
    registerStructuralRelationshipsFor(el, { headingContext: true });
    return {
      ...baseElement(el, 'link'),
      href: attr(el, 'href') || '',
      target: attrText(el, 'target'),
      aria_current: attrText(el, 'aria-current'),
      fragment_resolution: fragmentResolutionFor(el, linkFragmentResolutions)
    };
  });

  const buttonElements = visibleMatches('button, input[type="button"], input[type="submit"], input[type="reset"], [role="button"]');
  const buttons = buttonElements.map((el) => {
    registerReferencesFor(el);
    registerStructuralRelationshipsFor(el, { formContains: true, headingContext: true });
    return {
      ...baseElement(el, 'button', { includeControlValue: true }),
      type: attr(el, 'type') || '',
      value: textOf(el.value),
      disabled: !!el.disabled || attr(el, 'aria-disabled') === 'true',
      aria_controls: attrText(el, 'aria-controls'),
      aria_expanded: attrText(el, 'aria-expanded'),
      aria_selected: attrText(el, 'aria-selected'),
      aria_checked: attrText(el, 'aria-checked'),
      aria_pressed: attrText(el, 'aria-pressed')
    };
  });

  const formElements = visibleMatches('form');
  const forms = formElements.map((el) => {
    registerReferencesFor(el);
    registerStructuralRelationshipsFor(el, { headingContext: true });
    return {
      ...baseElement(el, 'form'),
      method: attrText(el, 'method'),
      action: attr(el, 'action') || '',
      name: attrText(el, 'name')
    };
  });

  const controlSelector = 'input:not([type="hidden"]), textarea, select, [role="textbox"], [role="combobox"], [role="checkbox"], [role="radio"], [role="switch"], [role="slider"]';
  const controlElements = visibleMatches(controlSelector);
  const implicitControlRole = (el) => {
    const explicitRole = roleOf(el);
    if (explicitRole) return explicitRole;
    const tag = tagOf(el);
    const type = inputTypeOf(el);
    if (tag === 'select') return el.multiple ? 'listbox' : 'combobox';
    if (tag === 'textarea') return 'textbox';
    if (tag !== 'input') return null;
    if (type === 'radio') return 'radio';
    if (type === 'checkbox') return 'checkbox';
    if (type === 'range') return 'slider';
    if (type === 'number') return 'spinbutton';
    if (type === 'search') return 'searchbox';
    return buttonLikeInputTypes.has(type) ? null : 'textbox';
  };
  const hasControlValue = (el) => {
    const tag = tagOf(el);
    if (tag === 'input' && ['checkbox', 'radio'].includes(inputTypeOf(el))) return !!el.checked;
    if ('value' in el) return String(el.value || '').length > 0;
    return false;
  };
  const nativeValidity = (el) => {
    if (!el.validity) return null;
    return {
      valid: !!el.validity.valid,
      value_missing: !!el.validity.valueMissing,
      type_mismatch: !!el.validity.typeMismatch,
      pattern_mismatch: !!el.validity.patternMismatch,
      too_long: !!el.validity.tooLong,
      too_short: !!el.validity.tooShort,
      range_underflow: !!el.validity.rangeUnderflow,
      range_overflow: !!el.validity.rangeOverflow,
      step_mismatch: !!el.validity.stepMismatch,
      bad_input: !!el.validity.badInput,
      custom_error: !!el.validity.customError
    };
  };
  const formControls = controlElements.map((el) => {
    registerReferencesFor(el);
    registerStructuralRelationshipsFor(el, { formContains: true, headingContext: true });
    const ariaInvalid = attrText(el, 'aria-invalid');
    const native = nativeValidity(el);
    return {
      ...baseElement(el, 'form_control'),
      type: attr(el, 'type') || '',
      name: attrText(el, 'name'),
      id: attrText(el, 'id'),
      label: maybeText(explicitLabelText(el)),
      wrapping_label: maybeText(wrappingLabelText(el)),
      placeholder: attrText(el, 'placeholder'),
      autocomplete: attrText(el, 'autocomplete'),
      required: !!el.required || attr(el, 'aria-required') === 'true',
      disabled: !!el.disabled || attr(el, 'aria-disabled') === 'true',
      readonly: !!el.readOnly || attr(el, 'readonly') !== null || attr(el, 'aria-readonly') === 'true',
      aria_invalid: ariaInvalid,
      invalid: ariaInvalid === 'true' || (native ? native.valid === false : false),
      native_validity: native,
      parent_form: formSummary(el.closest('form')),
      has_value: hasControlValue(el),
      checked: 'checked' in el ? !!el.checked : null,
      selected: 'selected' in el ? !!el.selected : null,
      aria_controls: attrText(el, 'aria-controls'),
      aria_expanded: attrText(el, 'aria-expanded'),
      aria_selected: attrText(el, 'aria-selected'),
      aria_checked: attrText(el, 'aria-checked'),
      aria_pressed: attrText(el, 'aria-pressed')
    };
  });
  const retainedFormControls = capped(
    'form_controls', formControls, 'max_form_controls_per_state'
  );
  const retainedFormControlIds = new Set(
    retainedFormControls.map((control) => control.element_id)
  );
  const formControlByElement = new Map(
    controlElements.map((el, index) => [el, formControls[index]])
  );
  const compactGroupReference = (el) => ({
    element_id: elementIdFor(el, tagOf(el) === 'legend' ? 'referenced' : ''),
    selector: selectorOf(el),
    xpath: xpathOf(el),
    tag: tagOf(el),
    role: roleOf(el) || null,
    text: maybeText(safeNodeText(el)),
    data_testid: attrText(el, 'data-testid')
  });
  const fieldsetLegend = (fieldset) => (
    tagOf(fieldset.firstElementChild) === 'legend'
      ? fieldset.firstElementChild
      : null
  );
  const fieldsetNameEvidence = (fieldset, legend) => {
    const labelledBy = labelledByText(fieldset);
    if (labelledBy) {
      return {
        accessible_name: labelledBy,
        naming_source: {
          type: 'aria-labelledby',
          text: labelledBy,
          reference_ids: String(attr(fieldset, 'aria-labelledby') || '')
            .split(/\s+/).filter(Boolean)
        }
      };
    }
    const ariaLabel = textOf(attr(fieldset, 'aria-label') || '');
    if (ariaLabel) {
      return {
        accessible_name: ariaLabel,
        naming_source: { type: 'aria-label', text: ariaLabel }
      };
    }
    const legendText = legend ? textOf(safeNodeText(legend)) : '';
    return {
      accessible_name: legendText,
      naming_source: legend ? {
        type: 'legend',
        ...compactGroupReference(legend)
      } : { type: 'none', text: null }
    };
  };
  const isReviewableGroupControl = (el) => (
    isVisible(el)
    && !el.disabled
    && attr(el, 'aria-disabled') !== 'true'
  );
  const memberLimit = Number.isFinite(limits.max_form_group_members_per_group)
    ? Math.max(0, limits.max_form_group_members_per_group)
    : 0;
  const formGroupDrafts = visibleMatches('fieldset').map((el) => {
    const legend = fieldsetLegend(el);
    if (!legend) return null;
    const memberElements = controlElements.filter(
      (control) => control.closest('fieldset') === el
    );
    if (!memberElements.some(isReviewableGroupControl)) return null;
    const nameEvidence = fieldsetNameEvidence(el, legend);
    if (!nameEvidence.accessible_name) return null;
    return { el, legend, memberElements, nameEvidence };
  }).filter(Boolean);
  const retainedFormGroupDrafts = capped(
    'form_groups', formGroupDrafts, 'max_form_groups_per_state'
  );
  const formGroups = retainedFormGroupDrafts.map((draft) => {
    const { el, legend, memberElements, nameEvidence } = draft;
    const retainedMemberElements = memberElements.filter((member) => {
      const control = formControlByElement.get(member);
      return control && retainedFormControlIds.has(control.element_id);
    });
    const includedMemberElements = retainedMemberElements.slice(0, memberLimit);
    if (!includedMemberElements.length) return null;

    registerReferencesFor(el);
    registerStructuralRelationshipsFor(el, { formContains: true, headingContext: true });
    addReferenced(legend, 'legend');
    addRelationship('labels', legend, el, 'legend');
    for (const member of includedMemberElements) {
      addRelationship('form_group_contains', el, member, 'descendant');
    }
    const members = includedMemberElements.map((member) => {
      const control = formControlByElement.get(member) || {};
      return {
        element_id: String(control.element_id || elementIdFor(member, 'form_control')),
        selector: String(control.selector || selectorOf(member)),
        xpath: String(control.xpath || xpathOf(member)),
        tag: String(control.tag || tagOf(member)),
        role: implicitControlRole(member),
        type: control.type || attrText(member, 'type'),
        name: control.name || attrText(member, 'name'),
        id: control.id || attrText(member, 'id'),
        data_testid: attrText(member, 'data-testid'),
        accessible_name: control.accessible_name || maybeText(approximateAccessibleName(member)),
        label: control.label || control.wrapping_label || maybeText(explicitLabelText(member) || wrappingLabelText(member)),
        disabled: !!control.disabled,
        checked: control.checked ?? null
      };
    });
    const form = el.closest('form');
    return {
      ...baseElement(el, 'form_group'),
      role: 'group',
      accessible_name: nameEvidence.accessible_name,
      data_testid: attrText(el, 'data-testid'),
      description: maybeText(describedByText(el)),
      naming_source: nameEvidence.naming_source,
      legend: compactGroupReference(legend),
      parent_form: form ? {
        ...formSummary(form),
        data_testid: attrText(form, 'data-testid')
      } : null,
      members,
      member_coverage: {
        total_count: memberElements.length,
        included_count: members.length,
        truncated: members.length < memberElements.length,
        limit: memberLimit
      }
    };
  }).filter(Boolean);
  if (formGroups.length < formGroupDrafts.length) {
    truncation.form_groups = {
      limit: limits.max_form_groups_per_state,
      original_count: formGroupDrafts.length,
      omitted_count: formGroupDrafts.length - formGroups.length
    };
  }

  const headingElements = visibleMatches(headingSelector);
  const headings = headingElements.map((el) => ({
    ...baseElement(el, 'heading'),
    level: headingLevelOf(el),
    heading_scope: headingScopeFor(el)
  }));

  const landmarkElements = visibleMatches(landmarkSelector);
  const landmarks = landmarkElements.map((el) => {
    registerReferencesFor(el);
    return {
      ...baseElement(el, 'landmark'),
      text_sample: textOf(el.innerText || el.textContent)
    };
  });

  const tableElements = visibleMatches('table, [role="table"], [role="grid"]');
  const tables = tableElements.map((el) => {
    registerReferencesFor(el);
    registerStructuralRelationshipsFor(el, { headingContext: true });
    const tableHeaders = Array.from(el.querySelectorAll('th, [role="columnheader"], [role="rowheader"]'));
    const headersById = new Map();
    const compactHeader = (header) => {
      const row = header.closest('tr, [role="row"]');
      const cells = row ? Array.from(row.children).filter((cell) => ['th', 'td'].includes(tagOf(cell)) || /^(cell|gridcell|columnheader|rowheader)$/.test(roleOf(cell))) : [];
      const headerId = attr(header, 'id') || '';
      const item = {
        id: headerId,
        element_id: elementIdFor(header, 'table_header'),
        selector: selectorOf(header),
        tag: tagOf(header),
        role: roleOf(header) || null,
        text: textOf(header.innerText || header.textContent),
        scope: attr(header, 'scope') || '',
        row_index: row ? Array.from(el.querySelectorAll('tr, [role="row"]')).indexOf(row) : -1,
        column_index: cells.indexOf(header)
      };
      if (headerId) headersById.set(headerId, item);
      return item;
    };
    const headers = tableHeaders.map(compactHeader);
    const dataCells = Array.from(el.querySelectorAll('td[headers], [role="cell"][headers], [role="gridcell"][headers]')).map((cell) => {
      const row = cell.closest('tr, [role="row"]');
      const cells = row ? Array.from(row.children).filter((item) => ['th', 'td'].includes(tagOf(item)) || /^(cell|gridcell|columnheader|rowheader)$/.test(roleOf(item))) : [];
      const headerIds = String(attr(cell, 'headers') || '').split(/\s+/).filter(Boolean);
      const associatedHeaders = headerIds.map((id) => headersById.get(id)).filter(Boolean);
      return {
        element_id: elementIdFor(cell, 'table_cell'),
        selector: selectorOf(cell),
        tag: tagOf(cell),
        role: roleOf(cell) || null,
        text: textOf(cell.innerText || cell.textContent),
        header_ids: headerIds,
        headers_all_resolved: headerIds.length > 0 && associatedHeaders.length === headerIds.length,
        associated_headers: associatedHeaders,
        row_index: row ? Array.from(el.querySelectorAll('tr, [role="row"]')).indexOf(row) : -1,
        column_index: cells.indexOf(cell)
      };
    });
    return {
      ...baseElement(el, 'table'),
      caption: maybeText((el.querySelector('caption') || {}).innerText || ''),
      header_count: headers.length,
      data_cell_count: Array.from(el.querySelectorAll('td, [role="cell"], [role="gridcell"]')).length,
      headers,
      data_cells: dataCells
    };
  });

  const focusSelector = [
    'a[href]',
    'button',
    'input:not([type="hidden"])',
    'textarea',
    'select',
    'summary',
    '[contenteditable]:not([contenteditable="false"])',
    '[tabindex]'
  ].join(',');
  const focusableElements = visibleMatches(focusSelector)
    .filter((el) => attr(el, 'tabindex') !== '-1' || ['a', 'button', 'input', 'textarea', 'select', 'summary'].includes(tagOf(el)));
  const focusables = focusableElements.map((el, index) => {
    registerReferencesFor(el);
    registerStructuralRelationshipsFor(el, { formContains: ['button', 'input', 'textarea', 'select'].includes(tagOf(el)), headingContext: true });
    const tabindexRaw = attrText(el, 'tabindex');
    const parsedTabindex = tabindexRaw === null ? null : Number.parseInt(tabindexRaw, 10);
    return {
      ...baseElement(el, 'focusable'),
      href: attr(el, 'href') || '',
      type: attr(el, 'type') || '',
      tabindex: tabindexRaw,
      tabindex_raw: tabindexRaw,
      tabindex_value: Number.isFinite(parsedTabindex) ? parsedTabindex : null,
      disabled: !!el.disabled || attr(el, 'aria-disabled') === 'true',
      dom_order_index: index,
      checked: 'checked' in el ? !!el.checked : null,
      selected: 'selected' in el ? !!el.selected : null,
      aria_controls: attrText(el, 'aria-controls'),
      aria_expanded: attrText(el, 'aria-expanded'),
      aria_selected: attrText(el, 'aria-selected'),
      aria_checked: attrText(el, 'aria-checked'),
      aria_pressed: attrText(el, 'aria-pressed')
    };
  });

  const cappedFocusables = capped('focusables', focusables, 'max_focusables_per_state');
  const focusOrder = cappedFocusables.map((item, index) => ({
    order: index + 1,
    element_id: item.element_id
  }));
  const rootLang = document.documentElement.getAttribute('lang')
    || document.documentElement.getAttribute('xml:lang')
    || '';
  const bodyLang = document.body
    ? (document.body.getAttribute('lang') || document.body.getAttribute('xml:lang') || '')
    : '';
  const pageLang = rootLang || bodyLang;
  const isPageLanguageScopeElement = (el) => el === document.documentElement || el === document.body;
  const nearestAncestorLang = (el) => {
    let current = el.parentElement;
    while (current && current !== document.documentElement && current !== document.body) {
      const value = current.getAttribute('lang') || current.getAttribute('xml:lang') || '';
      if (value) return value;
      current = current.parentElement;
    }
    return '';
  };
  const languageSampleSelector = [
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'p', 'li', 'blockquote', 'q', 'figcaption',
    'td', 'th', 'label', 'legend',
    '[lang]', '[xml\\:lang]'
  ].join(',');
  const languageSamples = visibleMatches(languageSampleSelector)
    .filter((el) => !isPageLanguageScopeElement(el))
    .map((el) => {
      const languageText = textOf(el.innerText || el.textContent || '');
      const localLang = attr(el, 'lang') || attr(el, 'xml:lang') || '';
      const ancestorLang = nearestAncestorLang(el);
      return {
        ...baseElement(el, 'language_sample'),
        language_text: languageText,
        word_count: languageText ? languageText.split(/\s+/).filter(Boolean).length : 0,
        root_lang: rootLang,
        body_lang: bodyLang,
        page_lang: pageLang,
        local_lang: localLang,
        ancestor_lang: ancestorLang,
        effective_lang: localLang || ancestorLang || pageLang
      };
    })
    .filter((item) => (
      item.language_text
      && (item.word_count >= 2 || (item.word_count === 1 && item.local_lang))
    ));

  const visualCueSelector = [
    '[role="status"]',
    '[role="alert"]',
    '[aria-current]',
    '[aria-selected]',
    '[aria-invalid]',
    '[aria-expanded]',
    '[aria-checked]',
    '[aria-pressed]',
    '[data-state]',
    '[data-status]',
    'output',
    'meter',
    'progress',
    'legend',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'p', 'li', 'span', 'div', 'button', 'a', 'label', 'strong', 'em', 'small'
  ].join(',');
  const visualCues = visibleMatches(visualCueSelector)
    .map((el) => {
      registerReferencesFor(el);
      registerStructuralRelationshipsFor(el, { headingContext: true });
      const text = textOf(el.innerText || el.textContent || '');
      const inlineStyle = attr(el, 'style') || '';
      const identity = `${attr(el, 'id') || ''} ${attr(el, 'class') || ''}`;
      const hasInlineColor = /\b(color|background(?:-color)?|border(?:-color)?)\s*:/i.test(inlineStyle);
      const hasStateAttribute = [
        'role', 'aria-current', 'aria-selected', 'aria-invalid', 'aria-expanded', 'aria-checked', 'aria-pressed', 'data-state', 'data-status'
      ].some((name) => el.hasAttribute(name));
      const hasCueIdentity = /(status|error|warning|success|invalid|valid|selected|active|inactive|required|legend)/i.test(identity);
      if (!text || text.length > 180 || (!hasInlineColor && !hasStateAttribute && !hasCueIdentity)) {
        return null;
      }
      const parent = el.parentElement;
      return {
        ...baseElement(el, 'visual_cue'),
        inline_style: textOf(inlineStyle, 300),
        has_inline_color: hasInlineColor,
        parent_computed_style: parent ? computedStyle(parent) : {},
        cue_attributes: {
          role: attr(el, 'role') || '',
          aria_current: attr(el, 'aria-current') || '',
          aria_selected: attr(el, 'aria-selected') || '',
          aria_invalid: attr(el, 'aria-invalid') || '',
          aria_expanded: attr(el, 'aria-expanded') || '',
          aria_checked: attr(el, 'aria-checked') || '',
          aria_pressed: attr(el, 'aria-pressed') || '',
          data_state: attr(el, 'data-state') || '',
          data_status: attr(el, 'data-status') || ''
        }
      };
    })
    .filter(Boolean);
  const referencedElements = Array.from(referencedById.values());
  const relationships = Array.from(relationshipByKey.values());
  const bodyText = textOf(document.body ? document.body.innerText : '', 1000000);

  return {
    schema_version: schemaVersion,
    state_id: stateId,
    state_context: stateContext,
    page: {
      url: document.location.href,
      title: document.title,
      document_lang: document.documentElement.lang || pageLang || '',
      html_lang: document.documentElement.getAttribute('lang'),
      body_lang: bodyLang || null,
      page_lang: pageLang,
      body_text_sample: textOf(bodyText),
      body_text_length: bodyText.length
    },
    referenced_elements: capped('referenced_elements', referencedElements, 'max_referenced_elements_per_state'),
    images: capped('images', images, 'max_images_per_state'),
    videos: capped('videos', videos, 'max_videos_per_state'),
    links: capped('links', links, 'max_links_per_state'),
    buttons: capped('buttons', buttons, 'max_buttons_per_state'),
    forms: capped('forms', forms, 'max_forms_per_state'),
    form_groups: formGroups,
    form_controls: retainedFormControls,
    headings: capped('headings', headings, 'max_headings_per_state'),
    landmarks: capped('landmarks', landmarks, 'max_landmarks_per_state'),
    tables: capped('tables', tables, 'max_tables_per_state'),
    language_samples: capped('language_samples', languageSamples, 'max_language_samples_per_state'),
    visual_cues: capped('visual_cues', visualCues, 'max_visual_cues_per_state'),
    focusables: cappedFocusables,
    focus_order: focusOrder,
    focus_traversal: [],
    relationships: capped('relationships', relationships, 'max_relationships_per_state'),
    extraction_metadata: {
      status: 'success',
      screenshot_path: screenshotPath,
      truncated: Object.keys(truncation).length > 0,
      truncation,
      limits
    }
  };
};
