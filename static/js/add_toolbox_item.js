var currentToolboxRow = null;

function getToolboxIcon() {
  var $picker = $('#toolbox_icon_picker');
  var val = $picker.find('input[type="hidden"]').val();
  return val || 'fas fa-wrench';
}

function setToolboxIcon(icon) {
  var $picker = $('#toolbox_icon_picker');
  if ($picker.length && $picker.data('bs.iconpicker')) {
    $picker.iconpicker('setIcon', icon || 'fas fa-wrench');
  }
}

function setToolboxModal(title, link, icon, heading) {
  $('#toolbox_title').val(title || '');
  $('#toolbox_link').val(link || '');
  setToolboxIcon(icon || 'fas fa-wrench');
  $('#toolbox-form-modal .modal-title').text(heading || 'Add Toolbox Item');
}

function makeToolboxInputs(id, title, link, icon) {
  var $wrap = $('<div class="toolbox-item-inputs" style="display:none"></div>');
  $wrap.append($('<input type="hidden" name="toolbox_item_id[]" class="toolbox-item-id-inp">').val(id));
  $wrap.append($('<input type="hidden" name="toolbox_title[]" class="toolbox-title-inp">').val(title));
  $wrap.append($('<input type="hidden" name="toolbox_link_url[]" class="toolbox-link-url-inp">').val(link));
  $wrap.append($('<input type="hidden" name="toolbox_icon[]" class="toolbox-icon-inp">').val(icon));
  return $wrap;
}

function makeToolboxRow(id, title, link, icon) {
  var $row = $('<div class="d-flex align-items-center toolbox-item"></div>');
  $row.attr('data-item-id', id);
  $row.attr('data-item-title', title);
  $row.attr('data-item-link', link);
  $row.attr('data-item-icon', icon);
  $row.append($('<i class="toolbox-item-icon" aria-hidden="true"></i>').addClass(icon));
  $row.append($('<span class="toolbox-item-title"></span>').text(title));
  $row.append(
    $('<a class="toolbox-item-link" target="_blank" rel="noopener noreferrer"></a>')
      .attr('href', link)
      .text(link)
  );
  $row.append(
    '<button type="button" class="btn btn-sm btn-secondary edit-toolbox-item ml-auto" data-toggle="modal" data-target="#toolbox-form-modal">Edit</button>'
  );
  return $row;
}

function updateToolboxRow($row, title, link, icon) {
  $row.attr('data-item-title', title);
  $row.attr('data-item-link', link);
  $row.attr('data-item-icon', icon);
  $row.find('.toolbox-item-title').text(title);
  $row.find('.toolbox-item-icon').attr('class', 'toolbox-item-icon ' + icon);
  $row.find('.toolbox-item-link').attr('href', link).text(link);
}

function fillToolboxInputs($inputs, title, link, icon) {
  $inputs.find('.toolbox-title-inp').val(title);
  $inputs.find('.toolbox-link-url-inp').val(link);
  $inputs.find('.toolbox-icon-inp').val(icon);
}

$(document).ready(function () {
  $('#add-toolbox-item-btn').on('click', function () {
    currentToolboxRow = null;
    setToolboxModal('', '', 'fas fa-wrench', 'Add Toolbox Item');
  });

  $(document).on('click', '.edit-toolbox-item', function () {
    var $row = $(this).closest('.toolbox-item');
    currentToolboxRow = $row;
    setToolboxModal(
      $row.attr('data-item-title'),
      $row.attr('data-item-link'),
      $row.attr('data-item-icon'),
      'Edit Toolbox Item'
    );
  });

  $('#save-toolbox-item').on('click', function () {
    var title = $.trim($('#toolbox_title').val()).slice(0, 26);
    var link = $.trim($('#toolbox_link').val());
    var icon = getToolboxIcon();
    if (!title) {
      $('#toolbox_title').focus();
      return;
    }
    if (!link) {
      $('#toolbox_link').focus();
      return;
    }
    if (link.indexOf('://') === -1) {
      link = 'https://' + link;
    }

    if (currentToolboxRow) {
      var $inputs = currentToolboxRow.data('inputs');
      if ($inputs) {
        fillToolboxInputs($inputs, title, link, icon);
      } else {
        $inputs = makeToolboxInputs(currentToolboxRow.attr('data-item-id'), title, link, icon);
        $('.form-container').append($inputs);
        currentToolboxRow.data('inputs', $inputs);
      }
      updateToolboxRow(currentToolboxRow, title, link, icon);
    } else {
      var $inputs = makeToolboxInputs('0', title, link, icon);
      $('.form-container').append($inputs);
      var $row = makeToolboxRow('0', title, link, icon);
      $row.data('inputs', $inputs);
      $('#toolbox-view-container').append($row);
    }
    $('#toolbox-form-modal').modal('hide');
  });
});
