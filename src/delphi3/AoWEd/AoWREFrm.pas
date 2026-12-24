unit AoWREFrm;

{ AoW resource modal editor, instance size $1FC, inherited fields only. }

{$R+,Q+}

interface
uses
  Classes, Controls, Forms,
  Engine, DisplayC, ResEForm;

type
  TAoWResourceEditForm = class;


  { TAoWResourceEditForm (instance size 508, VMT 0040BC6C) }
  TAoWResourceEditForm = class(TResourceEditForm)
  published
  public
    destructor Destroy; override;
    constructor CreateForm(AEngine: TEngine; Resource: TEResource; Done: TEditDoneEvent); override;
  end;


implementation
uses
  TerTSFrm, MDIForm;

constructor TAoWResourceEditForm.CreateForm(AEngine: TEngine; Resource: TEResource; Done: TEditDoneEvent);
begin
  inherited CreateForm(AEngine, Resource, Done);
  with MainForm do
    if HSMEdit.Activated then HSMEdit.PauseFrameUpdateLoop;
  ShowModal;
end;

destructor TAoWResourceEditForm.Destroy;
begin
  with MainForm do
    if HSMEdit.Activated then HSMEdit.ResumeFrameUpdateLoop;
  inherited Destroy;
end;


end.
