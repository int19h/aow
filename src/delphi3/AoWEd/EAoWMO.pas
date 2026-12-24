unit EAoWMO;

{ EAoWMO editor routines recovered from AoWEd.exe. }

{$R+,Q+}

interface
uses
  SysUtils, Classes, Controls, Forms,
  ComCtrls, Engine, HSEngine, AoWMapEF;

type
  TAoWMapObjEditForm = class;


  { TAoWMapObjEditForm (instance size 528, VMT 00417EC4; $20C FMapObject) }
  TAoWMapObjEditForm = class(TAoWMapEditForm)
  published
    MainPageControl: TPageControl; { +0204 }
    GeneralSheet: TTabSheet; { +0208 }
  public
    FMapObject: TMapObject; { $20C; 0041C745 }

    procedure RestoreObject; override;
    procedure EditDone; override;
    constructor CreateForm(Obj: TEObject; Done: TEditDoneEvent); override;
  end;


implementation
uses EItemHS;
constructor TAoWMapObjEditForm.CreateForm(Obj: TEObject; Done: TEditDoneEvent);
begin
  if not (Obj is THexagonSprite) then raise Exception.Create('EditObject needs to be a THexagonSprite descendant');
  FMapObject := TMapObject(Obj);
  inherited CreateForm(Obj, Done);
end;


procedure TAoWMapObjEditForm.RestoreObject;
begin
  FMapObject.Deactivate;
  inherited RestoreObject;
  FMapObject.Activate;
end;


procedure TAoWMapObjEditForm.EditDone;
begin
  inherited EditDone;
end;



end.
