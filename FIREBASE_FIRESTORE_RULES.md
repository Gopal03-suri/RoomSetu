# Firebase Firestore Security Rules for RoomSetu

Production-ready security rules are now stored in [roomsetu/firestore.rules](roomsetu/firestore.rules) and referenced by [roomsetu/firebase.json](roomsetu/firebase.json).

## Security Highlights
- **Default Deny**: All unmatched collections/documents are denied (`allow read, write: if false`).
- **Authentication Required**: Zero unauthenticated reads or writes anywhere.
- **Role-Escalation Prevention**:
  - Users can only create their own `/users/{uid}` document with `role` in `['tenant', 'owner', 'agent']`.
  - Users cannot modify `role`, `uid`, `isAdmin`, `is_staff`, or `is_superuser` on update.
- **Private Data Protection**: `/users/{uid}` and `/users/{uid}/wishlist` are readable/writable only by the owner or an admin.
- **Ownership Enforcement**:
  - `/listings/{id}`: Create requires `owner`/`agent`/`admin` and `ownerUid == request.auth.uid`; update/delete requires owner or admin.
  - `/bookings/{id}`: Readable only by tenant, owner, or admin; tenants can only create `pending` bookings and cancel their own.
  - `/chats/{id}` & `/matches/{id}`: Accessible strictly to conversation participants.
  - `/leads`, `/deals`, `/agentChats`, `/activities`: Restricted strictly to `agent`/`admin` owning `agentUid`.

## How to Deploy
Option A — Firebase Console:
1. Open [Firebase Console](https://console.firebase.google.com) → project `roomsetu-c5136`.
2. Go to **Firestore Database → Rules**.
3. Copy contents of `roomsetu/firestore.rules`, paste, and click **Publish**.

Option B — Firebase CLI:
```bash
cd roomsetu
firebase deploy --only firestore:rules
```
