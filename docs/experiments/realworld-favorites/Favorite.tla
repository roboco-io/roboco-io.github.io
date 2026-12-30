---- MODULE Favorite ----
EXTENDS Naturals
VARIABLES db, phase, count, mine
vars == <<db, phase, count, mine>>
Init == /\ db = 1 /\ phase = "liked" /\ count = 1 /\ mine = TRUE
Remove == /\ phase = "liked" /\ db' = 0 /\ phase' = "removed"
          /\ UNCHANGED <<count, mine>>
AddAgain == /\ phase \in {"removed", "read", "sent"} /\ db = 0
            /\ db' = 1 /\ UNCHANGED <<phase, count, mine>>
ReadCount == /\ phase = "removed" /\ count' = db /\ phase' = "read"
             /\ UNCHANGED <<db, mine>>
ReadMine == /\ phase = "read" /\ mine' = (db = 1) /\ phase' = "sent"
            /\ UNCHANGED <<db, count>>
Snapshot == /\ phase = "removed" /\ count' = db /\ mine' = (db = 1)
            /\ phase' = "sent" /\ UNCHANGED db
Done == /\ phase = "sent" /\ UNCHANGED vars
Next == Remove \/ ReadCount \/ ReadMine \/ AddAgain \/ Done
Consistent == (phase = "sent" /\ mine) => count >= 1
====
