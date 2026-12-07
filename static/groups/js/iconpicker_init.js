// Initialize fontawesome-iconpicker on every .iconpicker input.
// The plugin binds to the input; the .iconpicker-component sibling is the
// clickable preview, found via the shared .input-group container.
(function () {
  function ready(fn) {
    if (document.readyState !== 'loading') {
      fn();
    } else {
      document.addEventListener('DOMContentLoaded', fn);
    }
  }
  function init() {
    var jq = window.jQuery || (window.django && window.django.jQuery);
    if (!jq || !jq.fn || !jq.fn.iconpicker) {
      return setTimeout(init, 50);
    }
    jq('.iconpicker').each(function () {
      var $input = jq(this);
      if (!$input.data('iconpicker')) {
        $input.iconpicker();
      }
    });
  }
  ready(function () {
    // Run after admin's jquery.init.js has populated window.django.jQuery.
    setTimeout(init, 0);
  });
})();
