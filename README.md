# SC365 Installer

Installa e aggiorna l'integrazione **SC365** per Home Assistant (termoregolazione e VMC). L'integrazione è distribuita in anteprima a un gruppo ristretto
di tester: per usarla serve un **codice d'accesso personale**.

## Installazione (3 passi)

Serve [HACS](https://hacs.xyz/docs/use/) già installato.

1. **Aggiungi l'installer a HACS**
   [![Apri in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=404sidequests&repository=sc365-installer&category=integration)
   → **Scarica** → riavvia Home Assistant.
2. **Inserisci il codice d'accesso**
   [![Aggiungi integrazione](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=sc365_installer)
   → incolla il codice che hai ricevuto. SC365 viene scaricata subito.
   Poi **Impostazioni → Riparazioni → Riavvia** (o riavvia Home Assistant).
3. **Configura SC365**
   [![Aggiungi SC365](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=sc365)
   → utente, password e ID dispositivo dell'app del tuo impianto. Nelle opzioni puoi indicare
   l'IP del pannello per il funzionamento locale (Modbus) e le temperature VMC.

La dashboard **SC365** compare da sola nella barra laterale, con le tue stanze e le tue VMC.

## Aggiornamenti

Ogni 6 ore l'installer controlla se c'è una nuova versione e la installa da solo; poi in
**Riparazioni** trovi *Riavvia* per completare. Puoi disattivare l'installazione automatica
in Impostazioni → Dispositivi e servizi → SC365 Installer → Configura: in quel caso
l'aggiornamento compare in **Impostazioni → Aggiornamenti**.

## Codice d'accesso

Il codice è personale: non condividerlo. Se scade o viene revocato, Home Assistant ti
chiede di inserirne uno nuovo.
