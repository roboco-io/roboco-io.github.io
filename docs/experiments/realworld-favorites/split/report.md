# Favorite

TLC reached 10 states and 13 steps. The chart draws 10 states and 9 arrows.
The chart does not draw 4 steps that stay in one chart state.

## Consistent breaks
The shortest path has 4 steps:
0. phase="liked" db=1 mine=TRUE count=1
1. Remove: phase="removed" db=0 mine=TRUE count=1
2. ReadCount: phase="read" db=0 mine=TRUE count=0
3. AddAgain: phase="read" db=1 mine=TRUE count=0
4. ReadMine: phase="sent" db=1 mine=TRUE count=0

## Rules that hold
NoDeadlock
