// GUSTAVE au téléphone : garde l'application en vie pendant que le PC travaille, le temps de recevoir sa réponse. Application développée par Matthieu Lamotte.
package fr.xiii.gustave;

import android.app.*;
import android.content.*;
import android.content.pm.ServiceInfo;
import android.os.IBinder;

public class Veille extends Service {
    static final String CALME = "travail", VIF = "reponses";

    static void canaux(Context c) {
        NotificationManager n = c.getSystemService(NotificationManager.class);
        n.createNotificationChannel(new NotificationChannel(CALME, "GUSTAVE travaille", NotificationManager.IMPORTANCE_LOW));
        n.createNotificationChannel(new NotificationChannel(VIF, "Réponses et accords", NotificationManager.IMPORTANCE_HIGH));
    }

    static PendingIntent ouvrir(Context c, String fil, int n) {
        Intent i = new Intent(c, Fenetre.class).putExtra("fil", fil).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return PendingIntent.getActivity(c, n, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    @Override public int onStartCommand(Intent i, int f, int id) {
        canaux(this);
        Notification n = new Notification.Builder(this, CALME).setSmallIcon(R.drawable.signe).setContentTitle("GUSTAVE travaille").setContentText("Je te préviens dès que c'est fini.")
            .setContentIntent(ouvrir(this, "", 1)).setOngoing(true).build();
        startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        return START_NOT_STICKY;
    }

    @Override public void onTimeout(int id, int type) { stopSelf(); }
    @Override public IBinder onBind(Intent i) { return null; }
}
