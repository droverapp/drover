// Expose the admin's jQuery (window.django.jQuery) as window.jQuery so the
// fontawesome-iconpicker UMD build can find it. Registered before jquery.init.js
// runs, so re-expose after noConflict as well.
(function () {
  function expose() {
    if (!window.jQuery && window.django && window.django.jQuery) {
      window.jQuery = window.django.jQuery;
    }
  }
  expose();
  document.addEventListener('DOMContentLoaded', expose);
})();
