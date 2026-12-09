<?php
$host = $_SERVER['HTTP_HOST'] ?? '';
if (
    $host === 'localhost' || 
    strpos($host, 'localhost:') === 0 || 
    strpos($host, 'dev.') === 0
) {
    return;
}
$appId = $_ENV['ONESIGNAL_APP_ID'] ?? '447a15ed-44d0-4cdc-810c-f316c83173a5';
?>
<!-- OneSignal SDK -->
<script src="https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js" defer></script>
<script>
  window.OneSignalDeferred = window.OneSignalDeferred || [];
  OneSignalDeferred.push(async function(OneSignal) {
    await OneSignal.init({
      appId: "<?php echo $appId; ?>",
      notifyButton: {
        enable: true,
        position: 'bottom-right',
        size: 'medium',
        theme: 'default',
        text: {
          'tip.state.unsubscribed': 'Subscribe to notifications',
          'tip.state.subscribed': "You're subscribed to notifications",
          'tip.state.blocked': "You've blocked notifications",
          'message.prenotify': 'Click to subscribe to notifications',
          'message.action.subscribed': "Thanks for subscribing!",
          'message.action.resubscribed': "You're subscribed to notifications",
          'message.action.unsubscribed': "You won't receive notifications anymore",
          'dialog.main.title': 'Manage Site Notifications',
          'dialog.main.button.subscribe': 'SUBSCRIBE',
          'dialog.main.button.unsubscribe': 'UNSUBSCRIBE',
          'dialog.blocked.title': 'Unblock Notifications',
          'dialog.blocked.message': "Follow these instructions to allow notifications:"
        }
      },
    });
  });
</script>
