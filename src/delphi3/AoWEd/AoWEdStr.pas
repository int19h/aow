unit AoWEdStr;

{ The editor's resource strings. The original's PACKAGEINFO names the unit; its nine
  ResStringRecs (00421E74..00421EB4, IDs 65520..65528, in this order) sit right before the
  unit's finalization and initialization at 00421EBC, with no other code. Other units reach
  them through pointer cells, the code Delphi 3 emits for a resource string of another unit. }

interface

resourcestring
  DeleteSelectedHeroesStr = 'Do you want to delete the selected heroes?';
  DeleteSelectedItemsStr = 'Do you want to delete the selected items?';
  RemoveSelectedHeroesFromMapStr = 'Do you want to remove the selected heroes from the map?';
  RemoveSelectedItemsFromMapStr = 'Do you want to remove the selected items from the map?';
  RemoveLeaderFromMapStr = 'Do you want to remove this Leader from the map?';
  AlreadyRunningStr = 'AoWEd is already running';
  CannotRemoveSurfaceLevelStr = 'Cannot Remove Surface Level';
  RemoveSelectedLevelStr = 'Are you sure you want to remove the current map level?';
  UniqueRacesRequiredStr = 'Please make sure that all players have an unique race!';

implementation
uses TextEdDlg;
end.
